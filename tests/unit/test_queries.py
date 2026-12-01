"""UT-62..UT-69  Read-side queries: filters, sorting, pagination, running balance, notifications."""
import pytest

from securebank.ledger import (filter_transactions, paginate, running_balances, sort_transactions,
                               unread_count, unread_label)
from securebank.seed import SEED_TRANSACTIONS

TXNS = SEED_TRANSACTIONS


@pytest.mark.tc("UT-62")
def test_search_is_case_insensitive_substring():
    """Searching 'uber' returns exactly the Uber transaction (as in the live app)."""
    result = filter_transactions(TXNS, query="UBER")
    assert [t["description"] for t in result] == ["Uber"]


@pytest.mark.tc("UT-63")
def test_credit_and_debit_filters_partition_the_list():
    """Credits + debits = all transactions, credits are all >= 0 and debits all < 0."""
    credits = filter_transactions(TXNS, txn_type="credit")
    debits = filter_transactions(TXNS, txn_type="debit")
    assert len(credits) + len(debits) == len(TXNS)
    assert all(t["amount"] >= 0 for t in credits) and all(t["amount"] < 0 for t in debits)


@pytest.mark.tc("UT-64")
def test_account_filter_and_no_match():
    """Filtering by savings returns only savings rows; 'zzzz' returns none."""
    savings = filter_transactions(TXNS, account_id="acc-savings-1")
    assert {t["accountId"] for t in savings} == {"acc-savings-1"}
    assert filter_transactions(TXNS, query="zzzz") == []


@pytest.mark.tc("UT-65")
def test_sort_by_amount_both_directions():
    """Amount sort: largest credit first when descending, largest debit first when ascending."""
    desc = sort_transactions(TXNS, key="amount", descending=True)
    asc = sort_transactions(TXNS, key="amount", descending=False)
    assert desc[0]["amount"] == 3200.00
    assert asc[0]["amount"] == -124.50


@pytest.mark.tc("UT-66")
@pytest.mark.parametrize("page,info", [(1, "Showing 1–10 of 21"), (2, "Showing 11–20 of 21"),
                                       (3, "Showing 21–21 of 21")])
def test_pagination_info_text(page, info):
    """21 rows, 10 per page -> three pages with the app's 'Showing a–b of n' text."""
    assert paginate(list(range(21)), page=page).info == info


@pytest.mark.tc("UT-67")
def test_pagination_clamps_out_of_range_pages_and_rejects_bad_size():
    """Page 0 -> 1, page 99 -> last page; size 0 raises ValueError; empty list says 'No transactions'."""
    assert paginate(list(range(21)), page=0).page == 1
    assert paginate(list(range(21)), page=99).page == 3
    assert paginate([], page=1).info == "No transactions"
    with pytest.raises(ValueError):
        paginate([1, 2], size=0)


@pytest.mark.tc("UT-68")
def test_running_balance_matches_account_detail_page():
    """Checking detail page: balance after Jun 22 = 4,250.00, after Jun 21 = 1,050.00, after Jun 20 = 1,137.43."""
    checking = [t for t in TXNS if t["accountId"] == "acc-checking-1"]
    assert running_balances(checking, 4250.00)[:3] == [4250.00, 1050.00, 1137.43]


@pytest.mark.tc("UT-69")
def test_unread_notifications_count_and_label():
    """2 unread -> '2 unread notifications'; 1 -> '1 unread notification' (singular)."""
    notes = [{"isRead": False}, {"isRead": False}, {"isRead": True}, {"isRead": True}]
    assert unread_count(notes) == 2
    assert unread_label(2) == "2 unread notifications"
    assert unread_label(1) == "1 unread notification"
