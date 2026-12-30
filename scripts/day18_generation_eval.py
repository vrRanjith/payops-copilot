import argparse
import csv
import json
import time
from pathlib import Path
from statistics import mean

from app.evals.dataset import in_corpus, load_eval_set, validate
from app.evals.judges import cites_expected_source, judge_correctness, judge_faithfulness, refusal_correct
from app.rag import settings
from app.rag.answer import answer_question, format_sources
from app.rag.chunking import load_corpus
from app.rag.retrieve import Hit

parser = argparse.ArgumentParser()
parser.add_argument("--limit", type=int, default=None)
parser.add_argument("--ci", action="store_true")
parser.add_argument("--sleep", type=float, default=0.0, help="seconds to wait between items (rate limits)")
parser.add_argument("--prompt-version", default="v1", help="which prompts/rag_answer.<version>.md to evaluate")
args = parser.parse_args()

corpus = {c.source: c.tenant_id for c in load_corpus(settings.DOCS_DIR)}
items = load_eval_set()
if args.ci:
    items = in_corpus(items, corpus)
problems = validate(items, corpus)
if problems:
    raise SystemExit("Fix your eval set first:\n  " + "\n  ".join(problems))
items = items[: args.limit]

out_dir, label_dir = Path("reports"), Path("evals/labels")
out_dir.mkdir(exist_ok=True)
label_dir.mkdir(parents=True, exist_ok=True)

rows, review = [], []
prompt_ids: set[str] = set()
for n, item in enumerate(items, 1):
    trace: dict = {}
    start = time.perf_counter()
    ans = answer_question(item.question, item.tenant_id, prompt_version=args.prompt_version, trace=trace)
    row = {"id": item.id, "type": item.type, "should_refuse": item.should_refuse, "can_answer": ans.can_answer,
           "gate": trace.get("gate"), "latency_s": round(time.perf_counter() - start, 2),
           "refusal_ok": refusal_correct(item, ans), "answer": ans.answer,
           "faithful": None, "correct": None, "cites_expected": None}
    if ans.prompt_id:
        prompt_ids.add(ans.prompt_id)

    if ans.can_answer:
        # Rebuild exactly the sources text the answering model saw, so the judge sees the same evidence.
        hits = [Hit(h["id"], h["score"], "", h["source"], h["heading_path"], h["text"]) for h in trace["hits"]]
        sources_text = format_sources(hits)
        verdict, pid = judge_faithfulness(ans.answer, sources_text)
        row["faithful"], row["faithful_reasoning"] = verdict.passed, verdict.reasoning
        prompt_ids.add(pid)
        review.append({"id": item.id, "question": item.question, "answer": ans.answer, "sources": sources_text,
                       "judge_faithful": verdict.passed, "judge_reasoning": verdict.reasoning,
                       "human_faithful": "", "notes": ""})   # <- YOU fill human_faithful: pass / fail
        if not item.should_refuse:
            verdict, pid = judge_correctness(item.question, ans.answer, item.reference_answer)
            row["correct"], row["correct_reasoning"] = verdict.passed, verdict.reasoning
            row["cites_expected"] = cites_expected_source(item, ans)
            prompt_ids.add(pid)
    elif not item.should_refuse:
        row["correct"] = False   # refusing an answerable question is a wrong answer

    rows.append(row)
    flags = "refusal-ok" if row["refusal_ok"] else "REFUSAL-WRONG"
    if row["faithful"] is not None:
        flags += " faithful" if row["faithful"] else " UNFAITHFUL"
    if row["correct"] is not None:
        flags += " correct" if row["correct"] else " INCORRECT"
    print(f"[{n}/{len(items)}] {item.id:5} {item.type:13} {row['gate']:20} {flags}")
    if args.sleep and n < len(items):
        time.sleep(args.sleep)


def rate(values: list) -> float | None:
    values = [v for v in values if v is not None]
    return round(sum(values) / len(values), 3) if values else None


answerable = [r for r in rows if not r["should_refuse"]]
refuse = [r for r in rows if r["should_refuse"]]
summary = {
    "n_items": len(rows), "n_answerable": len(answerable), "n_refuse": len(refuse), "ci": args.ci,
    "correctness_rate": rate([r["correct"] for r in answerable]),
    "false_refusal_rate": rate([not r["can_answer"] for r in answerable]),
    "correct_refusal_rate": rate([not r["can_answer"] for r in refuse]),
    "faithfulness_rate": rate([r["faithful"] for r in rows]),
    "citation_hit_rate": rate([r["cites_expected"] for r in answerable]),
    "avg_latency_s": round(mean(r["latency_s"] for r in rows), 2) if rows else None,
    "prompt_ids": sorted(prompt_ids),
}

with (out_dir / "generation_items.jsonl").open("w", encoding="utf-8") as f:
    for r in rows:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
(out_dir / "generation.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
if review:
    with (label_dir / "day18_judge_review.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(review[0]))
        writer.writeheader()
        writer.writerows(review)

print("\n" + json.dumps(summary, indent=2))
print("\n-> reports/generation.json, reports/generation_items.jsonl, evals/labels/day18_judge_review.csv")