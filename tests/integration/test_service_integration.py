"""INT-01..INT-04  Integration of the service layer components:
HTTP API (Flask)  <->  ledger (business rules)  <->  query layer (filters/pagination)  <->  seed data.

Objective of each test is the hand-over BETWEEN components (data written by one
is read back consistently through another), not a single endpoint's behaviour.
"""
import pytest

from securebank.ledger import active_loan_total
from tests.api_fixtures import login


@pytest.mark.tc("INT-01")
def test_transfer_written_by_api_is_read_back_by_transactions_query(api_url):
    """Components: transfer endpoint -> ledger -> transactions query. Both legs appear with matching amounts."""
    s = login(api_url, "standard_user")
    s.post(f"{api_url}/transfers", json={"from_account": "acc-savings-1", "to_account": "acc-checking-1",
                                         "amount": 300, "memo": "Pohela Boishakh"}).raise_for_status()
    found = s.get(f"{api_url}/transactions", params={"q": "Pohela Boishakh"}).json()["items"]
    assert sorted(t["amount"] for t in found) == [-300, 300]
    assert {t["accountId"] for t in found} == {"acc-savings-1", "acc-checking-1"}
    assert s.get(f"{api_url}/accounts").json()["netWorth"] == 17050.00      # money conserved


@pytest.mark.tc("INT-02")
def test_payee_created_in_one_component_used_by_send_money(api_url):
    """Components: payee endpoint -> payee store -> send-money -> account balance + transaction log."""
    s = login(api_url, "standard_user")
    payee = s.post(f"{api_url}/payees", json={"name": "Nusrat Jahan", "bankName": "Dutch-Bangla Bank",
                                              "routingNumber": "021000021", "accountNumber": "20501234567"}).json()
    sent = s.post(f"{api_url}/send-money", json={"account_id": "acc-checking-1", "payee_id": payee["id"],
                                                 "amount": 40, "note": "Birthday gift"})
    assert sent.status_code == 201 and sent.json()["payee"] == "Nusrat Jahan"
    assert s.get(f"{api_url}/accounts/acc-checking-1").json()["balance"] == 4210.00
    newest = s.get(f"{api_url}/transactions", params={"size": 1}).json()["items"][0]
    assert newest["description"] == "Send Money — Nusrat Jahan" and newest["amount"] == -40
    # unsuccessful scenario: deleted payee can no longer be paid, and nothing is debited
    s.delete(f"{api_url}/payees/{payee['id']}")
    again = s.post(f"{api_url}/send-money", json={"account_id": "acc-checking-1", "payee_id": payee["id"],
                                                  "amount": 40})
    assert again.status_code == 400
    assert s.get(f"{api_url}/accounts/acc-checking-1").json()["balance"] == 4210.00


@pytest.mark.tc("INT-03")
def test_rejected_loan_not_persisted_valid_loan_updates_total(api_url):
    """Components: loan endpoint validation -> ledger -> loan list + aggregate total stay consistent."""
    s = login(api_url, "standard_user")
    bad = s.post(f"{api_url}/loans", json={"loanType": "Home", "account_id": "acc-checking-1", "amount": 300000,
                                           "termMonths": 36, "interestRate": 4.5, "purpose": "Flat in Mirpur"})
    assert bad.status_code == 400
    good = s.post(f"{api_url}/loans", json={"loanType": "Home", "account_id": "acc-checking-1", "amount": 20000,
                                            "termMonths": 60, "interestRate": 4.5, "purpose": "Flat in Mirpur"})
    assert good.status_code == 201
    body = s.get(f"{api_url}/loans").json()
    assert len(body["loans"]) == 7
    assert body["activeTotal"] == active_loan_total(body["loans"]) == 59300.00


@pytest.mark.tc("INT-04")
def test_user_data_is_isolated_and_reset_restores_seed(api_url):
    """Components: auth/session -> per-user ledgers -> reset. A transfer by one user never leaks to another."""
    alice = login(api_url, "standard_user")
    other = login(api_url, "error_user")
    alice.post(f"{api_url}/transfers", json={"from_account": "acc-checking-1", "to_account": "acc-savings-1",
                                             "amount": 1000}).raise_for_status()
    assert other.get(f"{api_url}/accounts/acc-checking-1").json()["balance"] == 4250.00
    assert alice.get(f"{api_url}/accounts/acc-checking-1").json()["balance"] == 3250.00
    alice.post(f"{api_url}/reset").raise_for_status()
    fresh = login(api_url, "standard_user")
    assert fresh.get(f"{api_url}/accounts/acc-checking-1").json()["balance"] == 4250.00
