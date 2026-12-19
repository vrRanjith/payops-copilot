import time

from app.config import LLM_MODEL
from app.llm import client

runbook = open("data/runbook.md", encoding="utf-8").read()
questions = ["How do I verify a webhook signature?", "What happens if my endpoint is down?",
             "Which events should I subscribe to for captured payments?"]


def run(prefix_fn, label: str) -> None:
    print(f"\n=== {label} ===")
    for q in questions:
        r = client.chat.completions.create(
            model=LLM_MODEL, max_tokens=2000,
            messages=[{"role": "system", "content": prefix_fn() + runbook}, {"role": "user", "content": q}],
        )
        details = getattr(r.usage, "prompt_tokens_details", None)
        cached = getattr(details, "cached_tokens", None) if details else None
        print(f"prompt_tokens={r.usage.prompt_tokens:6}  cached_tokens={cached}")
        time.sleep(3)


run(lambda: "", "stable prefix (cache CAN hit after the first call)")
run(lambda: f"Current time: {time.time()}\n", "timestamp at the top (the silent cache killer)")
