import re

_AMOUNT_RE = re.compile(r"^\d+\.\d{2}$")


def parse_rupees_to_paise(value: object) -> int:
    """Parse a positive rupee string like '100.00' into integer paise."""
    if not isinstance(value, str):
        raise ValueError("Amount must be a rupee string with two decimal places.")
    cleaned = value.strip()
    if not _AMOUNT_RE.match(cleaned):
        raise ValueError("Amount must be a non-negative string with two decimal places.")
    rupees_str, paise_str = cleaned.split(".")
    paise = int(rupees_str) * 100 + int(paise_str)
    if paise <= 0:
        raise ValueError("Amount must be greater than zero.")
    return paise


def format_paise(paise: int) -> str:
    """Format an integer paise amount as a two-decimal rupee string."""
    sign = "-" if paise < 0 else ""
    whole, rem = divmod(abs(paise), 100)
    return f"{sign}{whole}.{rem:02d}"
