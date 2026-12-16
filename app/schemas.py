from typing import Literal
from pydantic import BaseModel, Field


class PaymentIssue(BaseModel):
    gateway: Literal["stripe", "razorpay", "unknown"]
    issue_type: Literal[
        "payment_failed", "refund_delayed", "webhook_missing", "duplicate_charge", "other"
    ]

    transaction_id: str | None = Field(description="Gateway payment ID if mentioned, e.g. pay_... or pi_...")
    amount: float | None = Field(description="Amount in major units (499.00 not 49900), null if not stated")
    currency: str | None = Field(description="ISO 4217 code like INR or USD, null if unknown")
    urgency: Literal["low", "medium", "high"]
    summary: str = Field(description="One sentence, neutral, no customer personal data")