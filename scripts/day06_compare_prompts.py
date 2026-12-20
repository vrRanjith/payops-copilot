import json
import time
from collections import defaultdict

from app.extract import ExtractionError, extract_issue

FIELDS = ["gateway", "issue_type", "urgency", "transaction_id", "currency"]
golden = json.load(open("data/golden_tickets.json", encoding="utf-8"))

for version in ["v1", "v2"]:
    correct = defaultdict(int)
    failures = []
    prompt_id = version  # replaced by the real id after the first successful call
    for i, case in enumerate(golden):
        time.sleep(3)  # free-tier rate limits
        try:
            issue, prompt_id = extract_issue(case["ticket"], prompt_version=version)
        except ExtractionError as e:
            failures.append((i, "EXTRACTION_ERROR", str(e)))
            continue
        got = issue.model_dump()
        for f in FIELDS:
            if got[f] == case["expected"].get(f):
                correct[f] += 1
            else:
                failures.append((i, f, f"expected={case['expected'].get(f)!r} got={got[f]!r}"))
    print(f"\n=== {prompt_id} ===")
    for f in FIELDS:
        print(f"{f:15} {correct[f]}/{len(golden)}")
    for fail in failures:
        print("  ✗ ticket", *fail)
