"""UT-26..UT-48  Form validation rules (securebank.validators)."""
from datetime import date

import pytest

from securebank import validators as v
from securebank.seed import SEED_BILLERS

BAL = {"acc-checking-1": 4250.00, "acc-savings-1": 12800.00}


# ---------------------------------------------------------------- transfer
@pytest.mark.tc("UT-26")
def test_transfer_validation_order_from_then_to():
    """Empty form reports the From account first, then the To account."""
    assert v.validate_transfer(None, None, "", BAL) == v.MSG_SELECT_FROM
    assert v.validate_transfer("acc-savings-1", None, "", BAL) == v.MSG_SELECT_TO


@pytest.mark.tc("UT-27")
def test_transfer_same_account_rejected():
    """Transferring from an account to itself is not allowed."""
    assert v.validate_transfer("acc-checking-1", "acc-checking-1", "10", BAL) == v.MSG_SAME_ACCOUNT


@pytest.mark.tc("UT-28")
@pytest.mark.parametrize("amount", ["", "0", "-5", "abc"])
def test_transfer_invalid_amounts(amount):
    """Blank, zero, negative and text amounts -> 'Please enter a valid amount.'"""
    assert v.validate_transfer("acc-savings-1", "acc-checking-1", amount, BAL) == v.MSG_INVALID_AMOUNT


@pytest.mark.tc("UT-29")
def test_transfer_exact_balance_allowed_one_cent_over_rejected():
    """Boundary: 12800.00 from savings is allowed; 12800.01 is insufficient funds."""
    assert v.validate_transfer("acc-savings-1", "acc-checking-1", "12800.00", BAL) is None
    msg = v.validate_transfer("acc-savings-1", "acc-checking-1", "12800.01", BAL)
    assert msg == "Insufficient funds. Available balance: $12,800.00."


@pytest.mark.tc("UT-30")
def test_transfer_blocked_for_frozen_account():
    """Frozen account cannot transfer even with valid input."""
    assert v.validate_transfer("acc-savings-1", "acc-checking-1", "10", BAL, frozen=True) == v.MSG_FROZEN_TRANSFER


# ---------------------------------------------------------------- send money / payee
@pytest.mark.tc("UT-31")
def test_send_money_validation_order():
    """Send Money checks account, then payee, then amount."""
    assert v.validate_send_money(None, None, "") == v.MSG_SELECT_ACCOUNT
    assert v.validate_send_money("acc-checking-1", None, "") == v.MSG_SELECT_PAYEE
    assert v.validate_send_money("acc-checking-1", "payee-001", "0") == v.MSG_INVALID_AMOUNT
    assert v.validate_send_money("acc-checking-1", "payee-001", "25") is None


@pytest.mark.tc("UT-32")
def test_payee_required_fields():
    """Payee name then bank name are required."""
    assert v.validate_payee("", "", "", "") == v.MSG_PAYEE_NAME
    assert v.validate_payee("Nusrat Jahan", " ", "", "") == v.MSG_BANK_NAME


@pytest.mark.tc("UT-33")
@pytest.mark.parametrize("routing", ["12345678", "1234567890", "12345678a", ""])
def test_payee_routing_must_be_exactly_9_digits(routing):
    """Routing number boundary: 8 or 10 digits and letters are rejected."""
    assert v.validate_payee("Nusrat Jahan", "Dutch-Bangla Bank", routing, "12345678") == v.MSG_ROUTING


@pytest.mark.tc("UT-34")
@pytest.mark.parametrize("acct,ok", [("1234567", False), ("12345678", True),
                                     ("12345678901234567", True), ("123456789012345678", False)])
def test_payee_account_number_length_boundaries(acct, ok):
    """Account number boundary values: 7 X, 8 OK, 17 OK, 18 X."""
    result = v.validate_payee("Nusrat Jahan", "Dutch-Bangla Bank", "021000021", acct)
    assert (result is None) is ok


# ---------------------------------------------------------------- bill pay
@pytest.mark.tc("UT-35")
def test_bill_payment_date_in_past_rejected_today_allowed():
    """Boundary: yesterday is rejected; today and future dates are accepted."""
    today = date(2026, 11, 28)
    assert v.validate_bill_payment("a", "b", "50", date(2026, 11, 27), today) == v.MSG_PAST_DATE
    assert v.validate_bill_payment("a", "b", "50", today, today) is None
    assert v.validate_bill_payment("a", "b", "50", date(2026, 12, 15), today) is None


@pytest.mark.tc("UT-36")
def test_bill_payment_requires_biller():
    """Account selected but no biller -> 'Please select a biller.'"""
    assert v.validate_bill_payment("a", None, "50", None, date(2026, 11, 28)) == v.MSG_SELECT_BILLER


@pytest.mark.tc("UT-37")
def test_biller_search_is_case_insensitive_and_matches_reference():
    """'WATER' finds Metro Water Utility; 'acc-0042' finds City Electric Co."""
    assert [b["name"] for b in v.search_billers(SEED_BILLERS, "WATER")] == ["Metro Water Utility"]
    assert [b["name"] for b in v.search_billers(SEED_BILLERS, "acc-0042")] == ["City Electric Co."]


@pytest.mark.tc("UT-38")
def test_biller_search_no_match_and_blank_query():
    """'zzzz' returns no billers; a blank query returns the full list."""
    assert v.search_billers(SEED_BILLERS, "zzzz") == []
    assert len(v.search_billers(SEED_BILLERS, "  ")) == len(SEED_BILLERS)


# ---------------------------------------------------------------- loans
LOAN_OK = dict(loan_type="Student", account_id="acc-checking-1", amount="5000", term=12,
               rate="7.5", purpose="Tuition fee — Spring 2027")


def loan(**overrides):
    return v.validate_loan(**{**LOAN_OK, **overrides})


@pytest.mark.tc("UT-39")
def test_valid_loan_application():
    """A complete Student loan application passes validation."""
    assert loan() is None


@pytest.mark.tc("UT-40")
def test_loan_type_must_be_from_list():
    """Unknown loan type 'Crypto' is rejected."""
    assert loan(loan_type="Crypto") == v.MSG_LOAN_TYPE


@pytest.mark.tc("UT-41")
def test_loan_amount_boundaries():
    """Boundary: 250000 OK, 250000.01 too large, 0 invalid."""
    assert loan(amount="250000") is None
    assert loan(amount="250000.01") == v.MSG_LOAN_MAX
    assert loan(amount="0") == v.MSG_LOAN_AMOUNT


@pytest.mark.tc("UT-42")
@pytest.mark.parametrize("rate", ["", "0", "-2"])
def test_loan_rate_must_be_positive(rate):
    """Blank, zero and negative interest rates are rejected."""
    assert loan(rate=rate) == v.MSG_LOAN_RATE


@pytest.mark.tc("UT-43")
@pytest.mark.defect("DEF-02")
def test_loan_rate_upper_bound():
    """36 % is accepted, 1000 % is rejected (live app accepts 1000 % -> DEF-02)."""
    assert loan(rate="36") is None
    assert loan(rate="1000") == v.MSG_LOAN_RATE_MAX


@pytest.mark.tc("UT-44")
def test_loan_purpose_required():
    """Whitespace-only purpose -> 'Please describe the purpose of the loan.'"""
    assert loan(purpose="   ") == v.MSG_LOAN_PURPOSE


# ---------------------------------------------------------------- profile & password
@pytest.mark.tc("UT-45")
@pytest.mark.parametrize("email,expected", [("alex.morgan@example.com", None), ("bad-email", v.MSG_EMAIL),
                                            ("a@b", v.MSG_EMAIL), ("", v.MSG_EMAIL_REQUIRED)])
def test_email_validation(email, expected):
    """Email format validation (profile & forgot-password)."""
    assert v.validate_email(email) == expected


@pytest.mark.tc("UT-46")
@pytest.mark.parametrize("phone,ok", [("(415) 555-0101", True), ("+14155550101", True),
                                      ("abc", False), ("415-555-0101", False), ("+8801712345678", False)])
def test_phone_format(phone, ok):
    """Phone must be '(XXX) XXX-XXXX' or '+1XXXXXXXXXX' (a Bangladeshi +880 number is rejected)."""
    assert (v.validate_phone(phone) is None) is ok


@pytest.mark.tc("UT-47")
@pytest.mark.defect("DEF-04")
def test_profile_first_name_required():
    """An empty first name must not be saved (live app saves it -> DEF-04)."""
    assert v.validate_profile("", "Morgan", "alex.morgan@example.com", "(415) 555-0101") == v.MSG_FIRST_NAME


@pytest.mark.tc("UT-48")
@pytest.mark.parametrize("current,new,confirm,expected", [
    ("", "", "", v.MSG_PW_REQUIRED),
    ("wrong-pass", "newpass123", "newpass123", v.MSG_PW_CURRENT),
    ("old-pass-1", "abc", "abc", v.MSG_PW_SHORT),
    ("old-pass-1", "newpass123", "newpass124", v.MSG_PW_MISMATCH),
    ("old-pass-1", "old-pass-1", "old-pass-1", v.MSG_PW_SAME),
    ("old-pass-1", "Dhaka#2026", "Dhaka#2026", None),
])
def test_password_change_rules(current, new, confirm, expected):
    """Change-password rules incl. DEF-08 (same password) and DEF-09 (empty fields)."""
    assert v.validate_password_change("old-pass-1", current, new, confirm) == expected
