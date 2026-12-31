import re

# 13-19 digits, optionally separated by single spaces or dashes: "4111 1111 1111 1111", "4111-1111-1111-1111"

CANDIDATE = re.compile(r"\b\d(?:[ -]?\d){12,18}\b")


def luhn_valid(digits: str) -> bool:
    """The checksum every real card number passes. Filters out order ids and phone numbers that are just long.
    From the right: double every second digit, subtract 9 if the result is over 9, sum everything."""
    total = 0
    for i, ch in enumerate(reversed(digits)):
        d = int(ch)
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def redact_pans(text: str) -> str:
    """Replace every Luhn-valid 13-19 digit number with [CARD ****1234] (last 4 kept, like receipts do)."""
    def replace(m: re.Match) -> str:
        digits = re.sub(r"[ -]", "", m.group())
        return f"[CARD ****{digits[-4:]}]" if luhn_valid(digits) else m.group()
    return CANDIDATE.sub(replace, text)