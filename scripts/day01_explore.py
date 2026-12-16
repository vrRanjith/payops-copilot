import time
import openai

from app.config import LLM_MODEL
from app.llm import ask, client

print("=== Experiment 1: tokens per language/format ===")

def prompt_tokens(text:str) -> int:
    r = client.chat.completions.create(model=LLM_MODEL, max_tokens=5, messages=[{"role":"user","content":text}])
    return r.usage.prompt_tokens

print("Base URL:", client.base_url)
print("Model:", LLM_MODEL)
baseline = prompt_tokens("x") # fixed formatting overhead, subtracted below
samples = {
    "english": "The payment failed because the card was declined by the issuing bank.",
    "code":"def refund(txn_id: str) -> bool: return gateway.refund(txn_id).ok",
    "json": '{"txn_id": "pay_83f3k2, "status": "failed", "amount": 499.00}',
    "hindi": "भुगतान विफल हो गया क्योंकि बैंक ने कार्ड अस्वीकार कर दिया।",
}

for name, text in samples.items():
    print(f"{name:8} chars={len(text):3} tokens={prompt_tokens(text) - baseline + 1}")
    time.sleep(2)


print("\n=== Experiment 2: reasoning effort low vs high ===")
question = ("A merchant was charged twice for one order: once via a webhook retry and once via a client retry. "
            "List the 3 most likely root causes and how idempotency keys would prevent each.")
for effort in ["low", "high"]:
    try:
        r = ask(question, reasoning_effort=effort)
        print(f"effort={effort:5} out_tokens={r.output_tokens:5} latency={r.latency_s:5}s list_cost=${r.list_cost_usd}")
    except openai.BadRequestError as e:
        print(f"effort={effort}: rejected by this model → {e.message}")
    except (openai.InternalServerError, openai.RateLimitError) as e:
        print(f"effort={effort}: provider unavailable ({e.status_code}), retry later")

print("\n=== Experiment 3: temperature ===")
creative = "Invent a name for a payments startup. Reply with the name only."
for t in [0.0, 1.5]:
    names = [ask(creative, temperature=t, max_tokens=2000).text.strip() for _ in range(3)]
    print(f"temperature={t}: {names}")


print("\n=== Experiment 4: truncation ===")
r = ask("Explain how card payments flow from customer to bank in detail.", max_tokens=60)
print("finish_reason:", r.finish_reason)
print("text:", repr(r.text[:200]))