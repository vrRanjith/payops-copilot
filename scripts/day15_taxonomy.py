import argparse
import csv
from collections import Counter

parser = argparse.ArgumentParser()
parser.add_argument("--file", default="evals/labels/day15_review.csv")
args = parser.parse_args()

with open(args.file, encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))

labeled = [r for r in rows if r["verdict"].strip()]
if not labeled:
    raise SystemExit(f"No verdicts yet in {args.file}. Label some rows first (verdict = pass or fail).")

fails = [r for r in labeled if r["verdict"].strip().lower() == "fail"]
print(f"labeled {len(labeled)}/{len(rows)}   pass {len(labeled) - len(fails)}   fail {len(fails)}"
      f"   pass rate {(len(labeled) - len(fails)) / len(labeled):.0%}\n")

# One row can have several failures: "wrong_retrieval; missing_detail"
categories = Counter(
    c.strip().lower() for r in fails for c in r["failure"].replace(",", ";").split(";") if c.strip()
)
print(f"{'failure category':28} {'count':>5} {'% of fails':>10}")
for category, n in categories.most_common():
    print(f"{category:28} {n:5} {n / len(fails):10.0%}")

# Which gate produced the failures? Tells us whether to fix retrieval, the prompt, or the thresholds.
print(f"\n{'gate (for failed rows)':28} {'count':>5}")
for gate, n in Counter(r["gate"] for r in fails).most_common():
    print(f"{gate:28} {n:5}")