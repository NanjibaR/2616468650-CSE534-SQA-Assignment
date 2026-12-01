"""UT-01..UT-14  Money parsing, validation and formatting (securebank.money)."""
from decimal import Decimal

import pytest

from securebank.money import (format_currency, format_signed, is_valid_amount,
                              parse_amount, round_money)


@pytest.mark.tc("UT-01")
def test_parse_plain_number():
    """Plain numeric text '250' parses to Decimal 250."""
    assert parse_amount("250") == Decimal("250")


@pytest.mark.tc("UT-02")
def test_parse_strips_currency_symbol_and_commas():
    """'$1,250.50' (as typed by a user) parses to 1250.50."""
    assert parse_amount("$1,250.50") == Decimal("1250.50")


@pytest.mark.tc("UT-03")
@pytest.mark.parametrize("raw", ["", "   ", None])
def test_parse_empty_input_returns_none(raw):
    """Empty / whitespace / None input is not an amount."""
    assert parse_amount(raw) is None


@pytest.mark.tc("UT-04")
@pytest.mark.parametrize("raw", ["abc", "12a", "1.2.3", "NaN", "Infinity", True])
def test_parse_rejects_garbage_nan_and_infinity(raw):
    """Non-numeric, NaN, infinite and boolean input are rejected."""
    assert parse_amount(raw) is None


@pytest.mark.tc("UT-05")
def test_valid_amount_minimum_one_cent():
    """Boundary: 0.01 is the smallest payable amount."""
    assert is_valid_amount("0.01") is True


@pytest.mark.tc("UT-06")
@pytest.mark.parametrize("raw", ["0", "0.00", "-5", "-0.01"])
def test_zero_and_negative_amounts_are_invalid(raw):
    """Boundary: 0 and negative amounts are rejected ('Please enter a valid amount.')."""
    assert is_valid_amount(raw) is False


@pytest.mark.tc("UT-07")
@pytest.mark.defect("DEF-03")
def test_sub_cent_amount_is_invalid():
    """0.001 has more than 2 decimals and must be rejected (live app accepts it -> DEF-03)."""
    assert is_valid_amount("0.001") is False


@pytest.mark.tc("UT-08")
def test_two_decimal_amount_is_valid():
    """12.34 (two decimals) is a valid amount; 12.340 normalises to two decimals too."""
    assert is_valid_amount("12.34") and is_valid_amount("12.340")


@pytest.mark.tc("UT-09")
def test_format_currency_thousands_separator():
    """4250 is displayed as '$4,250.00' (Accounts page)."""
    assert format_currency(4250) == "$4,250.00"


@pytest.mark.tc("UT-10")
def test_format_currency_negative_overdraft_balance():
    """overdraft_user checking balance -342.18 is displayed as '-$342.18'."""
    assert format_currency(-342.18) == "-$342.18"


@pytest.mark.tc("UT-11")
def test_round_half_up_not_bankers_rounding():
    """2.675 rounds to 2.68 (half-up); float/banker's rounding would give 2.67."""
    assert round_money("2.675") == Decimal("2.68")


@pytest.mark.tc("UT-12")
def test_format_signed_credit_and_debit():
    """Transaction table uses +$3,200.00 for credits and -$87.43 for debits."""
    assert format_signed(3200) == "+$3,200.00"
    assert format_signed(-87.43) == "-$87.43"


@pytest.mark.tc("UT-13")
def test_format_large_amount_max_loan():
    """Max loan 250000 renders as '$250,000.00'."""
    assert format_currency(250000) == "$250,000.00"


@pytest.mark.tc("UT-14")
def test_parse_accepts_numeric_types():
    """Ints, floats and Decimals coming from JSON are accepted."""
    assert parse_amount(25) == Decimal("25")
    assert parse_amount(12.5) == Decimal("12.5")
    assert parse_amount(Decimal("7.10")) == Decimal("7.10")
