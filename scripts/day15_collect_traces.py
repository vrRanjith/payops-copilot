import argparse
import csv
import json
import time
from pathlib import Path

from app.rag.answer import answer_question

TRACE_FILE = Path("evals/traces/day15.jsonl")
REVIEW_FILE = Path("evals/labels/day15_review.csv")

parser = argparse.ArgumentParser()
parser.add_argument("--limit", type=int, default=None)
args = parser.parse_args()


questions = json.load(open("data/retrieval_eval.json", encoding="utf-8"))
extra = Path("data/day15_questions.json")
if extra.exists():
    questions += json.load(open(extra, encoding="utf-8"))
questions = questions[: args.limit]

TRACE_FILE.parent.mkdir(parents=True, exist_ok=True)
REVIEW_FILE.parent.mkdir(parents=True, exist_ok=True)

rows = []
with TRACE_FILE.open("w", encoding="utf-8") as f:
    for i, q in enumerate(questions, 1):
        trace: dict = {}
        start = time.perf_counter()
        try:
            ans = answer_question(q["question"], q["tenant_id"], trace=trace)
            answer, can_answer = ans.answer, ans.can_answer
            cited = [c.source for c in ans.citations]
        except Exception as e:  # a crash is a failure mode too: record it, don't stop the run
            answer, can_answer, cited = f"ERROR: {type(e).__name__}: {e}", False, []
            trace["gate"] = "error"
        record = {"id": f"t{i:03d}", "question": q["question"], "tenant_id": q["tenant_id"],
                  "answer": answer, "can_answer": can_answer, "cited_sources": cited,
                  "latency_s": round(time.perf_counter() - start, 2), **trace}
        f.write(json.dumps(record, ensure_ascii=False) + "\n")

        top = trace.get("hits", [])[:3]
        rows.append({
            "id": record["id"], "tenant_id": q["tenant_id"], "question": q["question"],
            "answer": answer, "can_answer": can_answer, "gate": trace.get("gate"),
            "cited_sources": " | ".join(cited),
            "top3_retrieved": " | ".join(f"{h['source']} ({h['score']})" for h in top),
            "verdict": "", "failure": "", "notes": "",   # left empty on purpose: we fill them in the CSV, not here
        })
        print(f"[{i}/{len(questions)}] {trace.get('gate', '?'):20} {q['question'][:60]}")

# utf-8-sig: Excel on Windows needs the BOM to show non-ASCII text correctly.
with REVIEW_FILE.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)

print(f"\ntraces -> {TRACE_FILE}\nreview sheet -> {REVIEW_FILE}  (fill in verdict / failure / notes)")
