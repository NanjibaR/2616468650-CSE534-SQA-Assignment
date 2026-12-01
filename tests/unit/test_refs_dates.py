"""UT-70..UT-76  Reference numbers and customer-local dates (securebank.refs / securebank.dates)."""
import random
from datetime import date, datetime, timezone
from unittest.mock import patch

import pytest

from securebank import dates
from securebank.dates import Clock, display_date, is_past, local_date, utc_date
from securebank.refs import RefGenerator, is_valid_ref, ref_date


@pytest.mark.tc("UT-70")
def test_reference_format_with_seeded_rng():
    """A seeded RNG gives a reproducible LOAN-YYYYMMDD-NNNN reference."""
    ref = RefGenerator(random.Random(7)).make("LOAN", date(2026, 11, 28))
    assert is_valid_ref(ref, "LOAN") and ref.startswith("LOAN-20261128-")


@pytest.mark.tc("UT-71")
def test_unknown_reference_prefix_raises():
    """Only TXN, SND, BILL and LOAN prefixes exist."""
    with pytest.raises(ValueError):
        RefGenerator().make("ABC", date(2026, 11, 28))


@pytest.mark.tc("UT-72")
@pytest.mark.parametrize("ref,ok", [("TXN-20261127-7812", True), ("SND-20261127-6396", True),
                                    ("BILL-20261127-2954", True), ("TXN-2026112-7812", False),
                                    ("txn-20261127-7812", False), ("", False)])
def test_reference_validation(ref, ok):
    """References captured from the live app are valid; malformed ones are not."""
    assert is_valid_ref(ref) is ok


@pytest.mark.tc("UT-73")
def test_reference_date_extraction():
    """ref_date('LOAN-20260615-1000') == 2026-06-15; garbage raises."""
    assert ref_date("LOAN-20260615-1000") == date(2026, 6, 15)
    with pytest.raises(ValueError):
        ref_date("not-a-ref")


@pytest.mark.tc("UT-74")
@pytest.mark.defect("DEF-06")
def test_dhaka_customer_local_date_differs_from_utc_after_midnight():
    """00:30 in Dhaka (18:30 UTC previous day): customer's date is 28 Nov, UTC date is 27 Nov.
    The live app uses the UTC date -> DEF-06."""
    instant = datetime(2026, 11, 27, 18, 30, tzinfo=timezone.utc)
    assert local_date(instant, "Asia/Dhaka") == date(2026, 11, 28)
    assert utc_date(instant) == date(2026, 11, 27)


@pytest.mark.tc("UT-75")
def test_clock_is_mockable():
    """Clock.now() can be patched, so 'today' never depends on the real system time."""
    fake = datetime(2027, 1, 1, 0, 5, tzinfo=timezone.utc)
    with patch.object(dates.Clock, "now", return_value=fake):
        assert Clock().today() == date(2027, 1, 1)


@pytest.mark.tc("UT-76")
def test_display_date_and_is_past():
    """Dates display as 'Nov 27, 2026'; 'is_past' is strict (today is not past)."""
    assert display_date(date(2026, 11, 27)) == "Nov 27, 2026"
    assert display_date(date(2026, 6, 5)) == "Jun 5, 2026"
    assert is_past(date(2026, 11, 27), date(2026, 11, 28))
    assert not is_past(date(2026, 11, 28), date(2026, 11, 28))
