import argparse
import json
import sys
from pathlib import Path

from app.evals.gate import check_regressions, check_thresholds

parser = argparse.ArgumentParser()
parser.add_argument("--thresholds", default="evals/thresholds.json")
parser.add_argument("--baseline", default=None)
parser.add_argument("--max-drop", type=float, default=0.05)
parser.add_argument("--save-baseline", action="store_true")
args = parser.parse_args()

config = json.loads(Path(args.thresholds).read_text(encoding="utf-8"))
retrieval = json.loads(Path("reports/retrieval.json").read_text(encoding="utf-8"))
generation = json.loads(Path("reports/generation.json").read_text(encoding="utf-8"))

# One flat dict of metrics, prefixed so names can't collide.
config_name = config["retrieval_config"]
if config_name not in retrieval["configs"]:
    sys.exit(f"reports/retrieval.json has no '{config_name}' results; run day17 with --configs {config_name}")
metrics = {f"retrieval.{k}": v for k, v in retrieval["configs"][config_name].items()}
metrics |= {f"generation.{k}": v for k, v in generation.items()}
rules = {f"retrieval.{k}": v for k, v in config["retrieval"].items()}
rules |= {f"generation.{k}": v for k, v in config["generation"].items()}

if args.save_baseline:
    Path("evals/baseline.json").write_text(json.dumps({k: metrics.get(k) for k in rules}, indent=2) + "\n",
                                           encoding="utf-8")
    print("saved evals/baseline.json")

print(f"{'metric':36} {'value':>7}  rule")
for name, rule in rules.items():
    value = metrics.get(name)
    shown = f"{value:7.3f}" if isinstance(value, (int, float)) else f"{'n/a':>7}"
    print(f"{name:36} {shown}  {rule}")

failures = check_thresholds(metrics, rules)
if args.baseline:
    baseline = json.loads(Path(args.baseline).read_text(encoding="utf-8"))
    failures += check_regressions(metrics, baseline, rules, args.max_drop)

n_items = f"{retrieval['n_items']} retrieval / {generation['n_items']} generation items"
if failures:
    print(f"\nEVAL GATE FAILED ({n_items}):\n  " + "\n  ".join(failures))
    sys.exit(1)
print(f"\nEVAL GATE PASSED ({n_items})")