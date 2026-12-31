from app.safety import luhn_valid, redact_pans


def test_luhn():
    assert luhn_valid("4111111111111111")       # Visa test card
    assert luhn_valid("5555555555554444")       # Mastercard test card
    assert not luhn_valid("4111111111111112")   # one digit off


def test_redacts_cards_in_any_common_format():
    for card in ["4111111111111111", "4111 1111 1111 1111", "4111-1111-1111-1111"]:
        out = redact_pans(f"customer card {card} was charged twice")
        assert out == "customer card [CARD ****1111] was charged twice"


def test_keeps_numbers_that_are_not_cards():
    text = "order 1234567890123 failed, call +91 98765 43210, amount 4999"
    assert redact_pans(text) == text   # 13 digits but fails Luhn; phone and amount untouched


def test_redacts_several_cards():
    out = redact_pans("4111111111111111 and 5555 5555 5555 4444")
    assert out == "[CARD ****1111] and [CARD ****4444]"