"""Money parsing, validation and formatting rules."""
from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

CENT = Decimal("0.01")
MAX_LOAN_AMOUNT = Decimal("250000")


def parse_amount(raw) -> Decimal | None:
    """Parse user input such as '1,250.50', '$40', 12 or 3.5 into a Decimal.

    Returns None for empty, non-numeric, NaN or infinite input.
    """
    if raw is None or isinstance(raw, bool):
        return None
    if isinstance(raw, (int, float, Decimal)):
        text = str(raw)
    else:
        text = str(raw).strip().replace(",", "").replace("$", "")
    if not text:
        return None
    try:
        value = Decimal(text)
    except InvalidOperation:
        return None
    if not value.is_finite():
        return None
    return value


def decimal_places(value: Decimal) -> int:
    exponent = value.normalize().as_tuple().exponent
    return max(0, -exponent) if isinstance(exponent, int) else 0


def is_valid_amount(raw) -> bool:
    """A payable amount must be > 0 and have at most 2 decimal places (whole cents)."""
    value = parse_amount(raw)
    return value is not None and value > 0 and decimal_places(value) <= 2


def round_money(value) -> Decimal:
    return Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP)


def format_currency(value) -> str:
    """Format like the app: 4250 -> '$4,250.00', -342.18 -> '-$342.18'."""
    amount = round_money(value)
    sign = "-" if amount < 0 else ""
    return f"{sign}${abs(amount):,.2f}"


def format_signed(value) -> str:
    """Transaction-table style: +$100.00 / -$25.00."""
    amount = round_money(value)
    return ("+" if amount >= 0 else "-") + f"${abs(amount):,.2f}"
