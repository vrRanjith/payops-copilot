import json
from typing import get_args

from app.schemas import PaymentIssue

golden = json.load(open("data/golden_tickets.json", encoding="utf-8"))
problems = 0

for i, case in enumerate(golden):
    for field, value in case["expected"].items():
        if field not in PaymentIssue.model_fields:
            print(f"ticket {i}: '{field}' is not a PaymentIssue field")
            problems += 1
            continue
        allowed = get_args(PaymentIssue.model_fields[field].annotation)
        is_enum = bool(allowed) and all(isinstance(a, str) for a in allowed)   # Literal[...] fields
        if is_enum and value not in allowed:
            print(f"ticket {i}: {field}={value!r} is impossible; allowed: {list(allowed)}")
            problems += 1
    currency = case["expected"].get("currency")
    if currency is not None and not (len(currency) == 3 and currency.isupper()):
        print(f"ticket {i}: currency={currency!r} must be an ISO code like INR, or null")
        problems += 1

print(f"\n{problems} label problem(s)" if problems else "All labels are valid for the schema.")
