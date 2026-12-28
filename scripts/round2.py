from app.config import LLM_MODEL
from app.llm import client
from app.prompts import load_prompt
from pydantic import BaseModel


_parse = getattr(client.chat.completions, "parse", None) or client.beta.chat.completions.parse

def rrf_fuse(result_lists: list[list[str]], k: int = 60, top_n: int = 5) -> list[tuple[str, float]]:
    scores = {}
    for hits in result_lists:
        for rank, h in enumerate(hits, 1):
            scores[h] = scores.get(h, 0) + 1 / (k + rank)
    return sorted(scores.items(), key=lambda item: item[1], reverse=True)[:top_n]


SYSTEM = "Extract the refund request from the ticket. currency must be an ISO 4217 code like INR or USD."
max_attempts=2

class ExtractionError(Exception):
    pass

class Refund(BaseModel):
    amount: float
    currency: str
    order_id: str

def error_rules(i: Refund) -> list[str]:
    errors = []
    if i.amount is not None and i.amount <= 0:
        errors.append("amount must be > 0")
    if i.currency is not None and not (len(i.currency) == 3 and i.currency.isupper()):
        errors.append(f"currency '{i.currency}' is not an ISO 4217 code like INR or USD")

    return errors if errors else []

def extract_refund(text: str) -> Refund:
    system = SYSTEM
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": f"Extract the payment issue from this ticket.\n\n<ticket>\n{text}\n</ticket>"},
    ]
    errors: list[str] = []
    for attempt in range(max_attempts):
        r = _parse(model=LLM_MODEL, messages=messages, response_format=Refund, max_tokens=8000)
        c = r.choices[0]
        if c.finish_reason != "stop" or c.message.parsed is None:
            raise ExtractionError(c.finish_reason)

        issue = c.message.parsed
        errors = error_rules(issue)
        if not errors:
            return issue
        
        print(f"attempt {attempt} failed business rules: {errors}")
        messages.append({"role": "assistant", "content": issue.model_dump_json()})
        messages.append({
            "role": "user",
            "content": "Your extraction violates these rules: " + "; ".join(errors)
            + ". Re-read the ticket and fix them. Use null if the value is not in the ticket.",
        })
    raise ExtractionError(f"still invalid after {max_attempts} attempts: {errors}")

def check_rules():
    ok = Refund(amount=500, currency="INR", order_id="A-1")
    assert error_rules(ok) == []
    assert error_rules(ok.model_copy(update={"currency": "rupees"})), "rupees should fail"
    assert error_rules(ok.model_copy(update={"currency": "inr"})), "inr should fail"
    assert error_rules(ok.model_copy(update={"amount": 0})), "0 should fail"
    print("rules OK")


if __name__ == "__main__":
    dense  = ["c1", "c2", "c3", "c4"]
    sparse = ["c9", "c3", "c1", "c7"]
    check_rules()
    print(rrf_fuse([dense, sparse]))
    print(extract_refund("Refund order A-1029, minus 500 rupees please"))
