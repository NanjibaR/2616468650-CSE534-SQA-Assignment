"""Form validation rules for every SecureBank form.

Messages are the exact strings shown by the live application. Each
validator returns the *first* error message (the app shows one banner at a
time) or None when the input is valid. The checking order matches the
order observed in the UI.
"""
from __future__ import annotations

import re
from datetime import date

from .money import MAX_LOAN_AMOUNT, decimal_places, is_valid_amount, parse_amount

# ---- Transfer ---------------------------------------------------------------
MSG_SELECT_FROM = "Please select a From account."
MSG_SELECT_TO = "Please select a To account."
MSG_SAME_ACCOUNT = "From and To accounts must be different."
MSG_INVALID_AMOUNT = "Please enter a valid amount."
MSG_FROZEN_TRANSFER = "Transfers are disabled while your account is frozen."


def insufficient_funds_message(available) -> str:
    from .money import format_currency
    return f"Insufficient funds. Available balance: {format_currency(available)}."


def validate_transfer(from_id, to_id, amount, balances: dict[str, float], frozen: bool = False):
    if frozen:
        return MSG_FROZEN_TRANSFER
    if not from_id:
        return MSG_SELECT_FROM
    if not to_id:
        return MSG_SELECT_TO
    if from_id == to_id:
        return MSG_SAME_ACCOUNT
    if not is_valid_amount(amount):
        return MSG_INVALID_AMOUNT
    available = balances.get(from_id, 0)
    if parse_amount(amount) > parse_amount(available):
        return insufficient_funds_message(available)
    return None


# ---- Send money / payees ------------------------------------------------------
MSG_SELECT_ACCOUNT = "Please select an account."
MSG_SELECT_PAYEE = "Please select a payee."
MSG_PAYEE_NAME = "Please enter the payee name."
MSG_BANK_NAME = "Please enter the bank name."
MSG_ROUTING = "Routing number must be exactly 9 digits."
MSG_ACCOUNT_NO = "Account number must be 8–17 digits."


def validate_send_money(account_id, payee_id, amount):
    if not account_id:
        return MSG_SELECT_ACCOUNT
    if not payee_id:
        return MSG_SELECT_PAYEE
    if not is_valid_amount(amount):
        return MSG_INVALID_AMOUNT
    return None


def validate_payee(name, bank, routing, account_number):
    if not (name or "").strip():
        return MSG_PAYEE_NAME
    if not (bank or "").strip():
        return MSG_BANK_NAME
    if not re.fullmatch(r"\d{9}", routing or ""):
        return MSG_ROUTING
    if not re.fullmatch(r"\d{8,17}", account_number or ""):
        return MSG_ACCOUNT_NO
    return None


# ---- Bill pay -----------------------------------------------------------------
MSG_SELECT_BILLER = "Please select a biller."
MSG_PAST_DATE = "Payment date cannot be in the past."


def validate_bill_payment(account_id, biller_id, amount, payment_date: date | None, today: date):
    if not account_id:
        return MSG_SELECT_ACCOUNT
    if not biller_id:
        return MSG_SELECT_BILLER
    if not is_valid_amount(amount):
        return MSG_INVALID_AMOUNT
    if payment_date is not None and payment_date < today:
        return MSG_PAST_DATE
    return None


def search_billers(billers: list[dict], query: str) -> list[dict]:
    """Case-insensitive 'contains' match on biller name or reference number."""
    q = (query or "").strip().lower()
    if not q:
        return list(billers)
    return [b for b in billers if q in b["name"].lower() or q in b.get("referenceNumber", "").lower()]


# ---- Loans ----------------------------------------------------------------------
LOAN_TYPES = ("Personal", "Auto", "Home", "Student")
LOAN_TERMS = (12, 24, 36, 48, 60)
# Testable assumption (no published spec): a consumer-loan APR above 36 % is
# rejected. 36 % is the widely used consumer-protection ceiling (e.g. US Military
# Lending Act). The live app has NO upper bound -> defect DEF-02.
MAX_INTEREST_RATE = 36
MSG_LOAN_TYPE = "Please select a loan type."
MSG_LOAN_ACCOUNT = "Please select a disbursement account."
MSG_LOAN_AMOUNT = "Please enter a valid loan amount."
MSG_LOAN_MAX = "Loan amount cannot exceed $250,000."
MSG_LOAN_RATE = "Please enter a valid interest rate."
MSG_LOAN_RATE_MAX = f"Interest rate cannot exceed {MAX_INTEREST_RATE}%."
MSG_LOAN_PURPOSE = "Please describe the purpose of the loan."


def validate_loan(loan_type, account_id, amount, term, rate, purpose):
    if loan_type not in LOAN_TYPES:
        return MSG_LOAN_TYPE
    if not account_id:
        return MSG_LOAN_ACCOUNT
    value = parse_amount(amount)
    if value is None or value <= 0 or decimal_places(value) > 2:
        return MSG_LOAN_AMOUNT
    if value > MAX_LOAN_AMOUNT:
        return MSG_LOAN_MAX
    if term not in LOAN_TERMS:
        return "Please select a loan term."
    r = parse_amount(rate)
    if r is None or r <= 0:
        return MSG_LOAN_RATE
    if r > MAX_INTEREST_RATE:
        return MSG_LOAN_RATE_MAX
    if not (purpose or "").strip():
        return MSG_LOAN_PURPOSE
    return None


# ---- Profile & password ---------------------------------------------------------
MSG_EMAIL = "Please enter a valid email address."
MSG_EMAIL_REQUIRED = "Please enter your email address."
MSG_PHONE = "Phone must be in format (XXX) XXX-XXXX or +1XXXXXXXXXX."
MSG_FIRST_NAME = "First name is required."
MSG_LAST_NAME = "Last name is required."
MSG_PW_CURRENT = "Current password is incorrect."
MSG_PW_REQUIRED = "Please fill in all password fields."
MSG_PW_SHORT = "New password must be at least 8 characters."
MSG_PW_MISMATCH = "New passwords do not match."
MSG_PW_SAME = "New password must be different from the current password."

EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]{2,}$")
PHONE_RE = re.compile(r"^(\(\d{3}\) \d{3}-\d{4}|\+1\d{10})$")


def validate_email(email) -> str | None:
    if not (email or "").strip():
        return MSG_EMAIL_REQUIRED
    return None if EMAIL_RE.match(email.strip()) else MSG_EMAIL


def validate_phone(phone) -> str | None:
    return None if PHONE_RE.match((phone or "").strip()) else MSG_PHONE


def validate_profile(first, last, email, phone):
    if not (first or "").strip():
        return MSG_FIRST_NAME          # live app saves an empty first name -> DEF-04
    if not (last or "").strip():
        return MSG_LAST_NAME
    return validate_email(email) or validate_phone(phone)


def validate_password_change(stored, current, new, confirm):
    if not current or not new or not confirm:
        return MSG_PW_REQUIRED         # live app says "Current password is incorrect." -> DEF-09
    if current != stored:
        return MSG_PW_CURRENT
    if len(new) < 8:
        return MSG_PW_SHORT
    if new != confirm:
        return MSG_PW_MISMATCH
    if new == stored:
        return MSG_PW_SAME             # live app accepts the same password -> DEF-08
    return None
