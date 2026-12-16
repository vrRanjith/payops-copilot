from app.config import LLM_MODEL
from app.llm import client
from app.schemas import PaymentIssue

# The parse() helper moved out of `beta` in newer openai SDK versions; support both.
_parse = getattr(client.chat.completions, "parse", None) or client.beta.chat.completions.parse

SYSTEM = (
    "You extract structured data from payment support tickets for an operations team. "
    "Only use information present in the ticket. If a field is not stated, use null "
    "(or 'unknown' /'other' for categories). Never guess transaction IDs or amounts."
)

class ExtractionError(Exception):
    pass


def business_errors(issue: PaymentIssue) -> list[str]:
    errors = []
    if issue.amount is not None and issue.amount < 0:
        errors.append("amount must be >= 0")
    if issue.currency is not None and not (len(issue.currency) == 3 and issue.currency.isupper()):
        errors.append(f"currency '{issue.currency}' is not an ISO 4217 code like INR or USD")
    tid = issue.transaction_id or ""
    if issue.gateway == "razorpay" and tid and not tid.startswith("pay_"):
        errors.append(f"Razorpay payment IDs start with 'pay_', got '{tid}'")
    if issue.gateway == "stripe" and tid and not tid.startswith(("pi_", "ch_")):
        errors.append(f"stripe IDs start with 'pi_' or 'ch_', got '{tid}'")
    
    return errors


def extract_issue(ticket_text: str, max_attempts: int = 2) -> PaymentIssue:
    messages = [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": f"Extract the payment issue from this ticket.\n\n<ticket>\n{ticket_text}\n</ticket>"},
    ]

    errors: list[str] = []
    for attempt in range(1, max_attempts + 1):
        r = _parse(model=LLM_MODEL, messages=messages, response_format=PaymentIssue, max_tokens=8000)
        choice = r.choices[0]
        if choice.finish_reason != "stop" or choice.message.parsed is None:
            raise ExtractionError(f"unusable response: finish_reason={choice.finish_reason}")

        issue = choice.message.parsed
        errors = business_errors(issue)
        if not errors:
            return issue
        
        print(f"attempt {attempt} failed business rules: {errors}")
        messages.append({"role": "assistant", "content": issue.model_dump_json()})
        messages.append({
            "role": "user",
            "content": "Your extraction violates these rules: " + "; ".join(errors)
            + ". Re-read the ticket and fix them. use null if the value is not in the ticket.",
        })

    raise ExtractionError(f"still invalid after {max_attempts} attempts: {errors}")