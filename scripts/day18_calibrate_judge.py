import argparse
import csv
import time

from app.evals.calibration import agreement, confusion, tnr, tpr

FILE = "evals/labels/day18_judge_review.csv"

parser = argparse.ArgumentParser()
parser.add_argument("--rejudge", action="store_true", help="re-run the judge on every row before comparing")
parser.add_argument("--version", default="v1", help="judge prompt version for --rejudge")
parser.add_argument("--sleep", type=float, default=0.0, help="seconds to wait between judge calls (rate limits)")
args = parser.parse_args()

with open(FILE, encoding="utf-8-sig", newline="") as f:
    all_rows = list(csv.DictReader(f))

if args.rejudge:
    from app.evals.judges import judge_faithfulness  # lazy: only needs the LLM when re-judging
    for n, r in enumerate(all_rows, 1):
        verdict, prompt_id = judge_faithfulness(r["answer"], r["sources"], version=args.version)
        r["judge_faithful"], r["judge_reasoning"] = str(verdict.passed), verdict.reasoning
        print(f"[{n}/{len(all_rows)}] {r['id']:6} judge={'pass' if verdict.passed else 'fail'}")
        if args.sleep and n < len(all_rows):
            time.sleep(args.sleep)
    with open(FILE, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(all_rows[0]))
        writer.writeheader()
        writer.writerows(all_rows)
    print(f"re-judged with {prompt_id}\n")

def cell(r: dict, col: str) -> str:
    return (r.get(col) or "").strip().lower()   # None when a spreadsheet dropped a row's trailing empty cells


rows = [r for r in all_rows if cell(r, "human_faithful")]
if not rows:
    raise SystemExit(f"No human labels yet: fill the human_faithful column in {FILE} (pass / fail).")

human = [cell(r, "human_faithful") == "pass" for r in rows]
judge = [cell(r, "judge_faithful") == "true" for r in rows]
c = confusion(human, judge)

print(f"{len(rows)} answers labeled by you   (you failed {human.count(False)}, judge failed {judge.count(False)})\n")
print("                 judge pass   judge fail")
print(f"you pass         {c['tp']:10}   {c['fn']:10}")
print(f"you fail         {c['fp']:10}   {c['tn']:10}\n")
print(f"agreement {agreement(c):.0%}   TPR {tpr(c):.0%}   TNR {tnr(c):.0%}")
if human.count(False) < 5:
    print("\nWARNING: fewer than 5 answers you failed, so TNR is based on almost nothing. "
          "Add known-bad answers (Day 18, section 2.8) before trusting it.")

print("\nDisagreements (read the judge's reasoning: is the judge wrong, or were you?):")
for r, h, j in zip(rows, human, judge):
    if h != j:
        print(f"\n--- {r['id']}  you={'pass' if h else 'fail'}  judge={'pass' if j else 'fail'}")
        print(f"Q: {r['question'][:120]}")
        print(f"judge reasoning: {r['judge_reasoning'][:500]}")