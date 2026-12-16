from app.extract import business_errors
from app.schemas import PaymentIssue


def make(**overrides):
    base = dict(gateway="razorpay", issue_type="payment_failed", transaction_id="pay_123",
                amount=499.0, currency="INR", urgency="high", summary="Payment failed.")
    return PaymentIssue(**{**base, **overrides})


def test_valid_issue_has_no_errors():
    assert business_errors(make()) == []


def test_negative_amount_rejected():
    assert any("amount" in e for e in business_errors(make(amount=-5)))


def test_bad_currency_rejected():
    assert any("currency" in e for e in business_errors(make(currency="rupees")))


def test_gateway_id_mismatch_rejected():
    assert any("Razorpay" in e for e in business_errors(make(transaction_id="pi_abc")))