import argparse
import csv
import json
import random
from collections import defaultdict
from pathlib import Path

from app.observability import traces_with_feedback

OUT = Path("evals/labels/day20_review.csv")

parser = argparse.ArgumentParser()
parser.add_argument("--random", type=int, default=10, help="how many ordinary traces to sample at random")
parser.add_argument("--seed", type=int, default=7)
args = parser.parse_args()

traces = traces_with_feedback()
if not traces:
    raise SystemExit("No traces yet. Call /ask a few times first (Swagger at http://127.0.0.1:8000/docs).")

# Priority order: what users disliked, then what the system refused, then a random slice of everything else
# (the random slice catches the failures nobody complained about).
thumbs_down = [t for t in traces if t["rating"] == -1]
refusals = [t for t in traces if not t["can_answer"] and t["rating"] != -1]
rest = [t for t in traces if t not in thumbs_down and t not in refusals]
picked = thumbs_down + refusals + random.Random(args.seed).sample(rest, min(args.random, len(rest)))

rows = []
for t in picked:
    trace = json.loads(t["trace_json"])
    reason = "thumbs_down" if t["rating"] == -1 else ("refused" if not t["can_answer"] else "random")
    rows.append({
        "id": t["trace_id"][:8], "tenant_id": t["tenant_id"], "question": t["question"], "answer": t["answer"],
        "can_answer": bool(t["can_answer"]), "gate": t["gate"],
        "cited_sources": "", "top3_retrieved": " | ".join(f"{h['source']} ({h['score']})"
                                                           for h in trace.get("hits", [])[:3]),
        "verdict": "", "failure": "", "notes": f"[{reason}] {t['comment'] or ''}".strip(),
    })
OUT.parent.mkdir(parents=True, exist_ok=True)
with OUT.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
print(f"{len(traces)} traces -> {len(rows)} to review ({len(thumbs_down)} thumbs down, {len(refusals)} refusals,"
      f" {len(rows) - len(thumbs_down) - len(refusals)} random) -> {OUT}\n")

# Online metrics per variant. Read the n column before the rates: tiny n means the difference is noise.
stats = defaultdict(lambda: {"n": 0, "rated": 0, "up": 0, "refused": 0, "ms": 0})
for t in traces:
    s = stats[t["variant"]]
    s["n"] += 1
    s["refused"] += not t["can_answer"]
    s["ms"] += t["total_ms"] or 0
    if t["rating"] is not None:
        s["rated"] += 1
        s["up"] += t["rating"] == 1
print(f"{'variant':8} {'n':>5} {'rated':>6} {'thumbs-up':>10} {'refused':>8} {'avg ms':>7}")
for name, s in sorted(stats.items()):
    up = f"{s['up'] / s['rated']:.0%}" if s["rated"] else "-"
    print(f"{name:8} {s['n']:5} {s['rated']:6} {up:>10} {s['refused'] / s['n']:8.0%} {s['ms'] / s['n']:7.0f}")
if min(s["rated"] for s in stats.values()) < 100:
    print("\nFewer than ~100 ratings per variant: don't pick a winner from this. Compare the prompts offline:"
          "\n  uv run python -m scripts.day18_generation_eval --prompt-version v2")
