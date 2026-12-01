"""UT-49..UT-61  Ledger commands: transfer, send money, bill pay, loans (securebank.ledger).

The clock and the reference-number RNG are mocked so results are deterministic.
"""
from datetime import date, datetime, timezone
from unittest.mock import Mock

import pytest

from securebank.dates import Clock
from securebank.ledger import ValidationError
from securebank.refs import RefGenerator
from securebank.seed import SEED_BILLERS, overdraft_bank, standard_bank

FIXED_NOW = datetime(2026, 11, 28, 4, 0, tzinfo=timezone.utc)   # 10:00 in Dhaka


@pytest.fixture
def bank():
    rng = Mock()
    rng.randint.return_value = 4321          # mocked dependency -> predictable reference IDs
    return standard_bank(clock=Clock(FIXED_NOW), refs=RefGenerator(rng))


@pytest.mark.tc("UT-49")
def test_transfer_moves_money_between_own_accounts(bank):
    """$100 savings -> checking: 12800->12700 and 4250->4350 (same as live app)."""
    bank.transfer("acc-savings-1", "acc-checking-1", "100", memo="Eid shopping fund")
    assert bank.accounts["acc-savings-1"].balance == 12700.00
    assert bank.accounts["acc-checking-1"].balance == 4350.00


@pytest.mark.tc("UT-50")
def test_transfer_creates_debit_and_credit_entries_with_memo(bank):
    """A transfer logs two transactions (debit + credit) whose descriptions include the memo."""
    before = len(bank.transactions)
    bank.transfer("acc-savings-1", "acc-checking-1", "100", memo="Eid shopping fund")
    credit, debit = bank.transactions[0], bank.transactions[1]
    assert len(bank.transactions) == before + 2
    assert debit["amount"] == -100 and debit["description"] == "Transfer to Everyday Checking — Eid shopping fund"
    assert credit["amount"] == 100 and credit["description"] == "Transfer from High-Yield Savings — Eid shopping fund"


@pytest.mark.tc("UT-51")
def test_transfer_reference_uses_mocked_clock_and_rng(bank):
    """Reference is TXN-<local date>-<rng>: TXN-20261128-4321."""
    result = bank.transfer("acc-savings-1", "acc-checking-1", "10")
    assert result["refId"] == "TXN-20261128-4321"
    bank.refs.rng.randint.assert_called_once_with(1000, 9999)


@pytest.mark.tc("UT-52")
def test_failed_transfer_leaves_state_unchanged(bank):
    """Insufficient funds raises and changes no balance or transaction."""
    snapshot = bank.snapshot()
    with pytest.raises(ValidationError, match="Insufficient funds"):
        bank.transfer("acc-savings-1", "acc-checking-1", "99999")
    assert bank.net_worth() == snapshot.net_worth()
    assert len(bank.transactions) == len(snapshot.transactions)


@pytest.mark.tc("UT-53")
def test_transfer_total_money_is_conserved(bank):
    """Net worth is identical before and after any internal transfer."""
    before = bank.net_worth()
    bank.transfer("acc-checking-1", "acc-savings-1", "1234.56")
    assert bank.net_worth() == before == 17050.00


@pytest.mark.tc("UT-54")
def test_send_money_debits_account_and_logs_payee(bank):
    """Sending $25 to Rahul Sharma debits checking and logs 'Send Money — Rahul Sharma'."""
    result = bank.send_money("acc-checking-1", "payee-001", "25")
    assert bank.accounts["acc-checking-1"].balance == 4225.00
    assert bank.transactions[0]["description"] == "Send Money — Rahul Sharma"
    assert result["refId"].startswith("SND-20261128-")


@pytest.mark.tc("UT-55")
def test_send_money_to_unknown_payee_is_rejected(bank):
    """A payee id that does not exist cannot receive money."""
    with pytest.raises(ValidationError, match="select a payee"):
        bank.send_money("acc-checking-1", "payee-999", "25")


@pytest.mark.tc("UT-56")
def test_future_bill_is_scheduled_not_debited(bank):
    """Bill dated 2026-12-15 is queued; balance does not change today."""
    water = SEED_BILLERS[1]
    result = bank.pay_bill("acc-checking-1", water, "50", date(2026, 12, 15))
    assert result["scheduled"] is True
    assert bank.accounts["acc-checking-1"].balance == 4250.00
    assert len(bank.scheduled_bills) == 1


@pytest.mark.tc("UT-57")
def test_bill_paid_today_is_debited_immediately(bank):
    """Bill dated today debits the account and logs the biller name."""
    electric = SEED_BILLERS[0]
    bank.pay_bill("acc-checking-1", electric, "124.50", date(2026, 11, 28))
    assert bank.accounts["acc-checking-1"].balance == 4125.50
    assert bank.transactions[0]["description"] == "City Electric Co."


@pytest.mark.tc("UT-58")
def test_new_loan_is_pending_and_raises_active_total(bank):
    """A new $5,000 loan is 'pending' and the active total rises 39,300 -> 44,300."""
    assert bank.active_loan_total() == 39300.00
    loan = bank.apply_loan("Student", "acc-checking-1", "5000", 12, "7.5", "Laptop for university")
    assert loan["status"] == "pending" and loan["refId"] == "LOAN-20261128-4321"
    assert bank.active_loan_total() == 44300.00


@pytest.mark.tc("UT-59")
@pytest.mark.defect("DEF-01")
def test_active_loan_total_excludes_closed_loans(bank):
    """Seed loans: 15,000+9,800+2,500+12,000 (pending/approved) = 39,300; closed loans excluded.
    The live app shows $24,300 for error_user -> DEF-01."""
    assert bank.active_loan_total() == 39300.00


@pytest.mark.tc("UT-60")
def test_overdraft_net_worth_and_flag():
    """overdraft_user: -342.18 + 1,250.00 = 907.82 and checking is flagged overdrawn."""
    bank = overdraft_bank()
    assert bank.net_worth() == 907.82
    assert bank.accounts["acc-checking-1"].is_overdrawn
    assert not bank.accounts["acc-savings-1"].is_overdrawn


@pytest.mark.tc("UT-61")
def test_frozen_bank_cannot_send_money(bank):
    """frozen status blocks Send Money."""
    bank.status = "frozen"
    with pytest.raises(ValidationError, match="frozen"):
        bank.send_money("acc-checking-1", "payee-001", "10")
