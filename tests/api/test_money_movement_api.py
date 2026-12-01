"""API-11..API-22  Transfers, transactions, payees, bills and loans endpoints."""
import pytest

from tests.api_fixtures import login

TRANSFER = {"from_account": "acc-savings-1", "to_account": "acc-checking-1", "amount": 100,
            "memo": "Eid shopping fund"}


@pytest.mark.tc("API-11")
def test_create_transfer_201_and_state_change(client, api_url):
    """POST /api/transfers -> 201 with TXN reference; balances change on the server."""
    r = client.post(f"{api_url}/transfers", json=TRANSFER)
    assert r.status_code == 201
    assert r.json()["refId"].startswith("TXN-") and r.json()["amount"] == 100
    balances = {a["id"]: a["balance"] for a in client.get(f"{api_url}/accounts").json()["accounts"]}
    assert balances == {"acc-checking-1": 4350.00, "acc-savings-1": 12700.00}


@pytest.mark.tc("API-12")
@pytest.mark.parametrize("amount", [0, -5, "abc", None])
def test_transfer_invalid_amount_400_no_state_change(client, api_url, amount):
    """Invalid amounts -> 400 'Please enter a valid amount.' and no balance change."""
    r = client.post(f"{api_url}/transfers", json={**TRANSFER, "amount": amount})
    assert r.status_code == 400 and r.json()["error"] == "Please enter a valid amount."
    assert client.get(f"{api_url}/accounts").json()["netWorth"] == 17050.00
    assert client.get(f"{api_url}/accounts/acc-savings-1").json()["balance"] == 12800.00


@pytest.mark.tc("API-13")
def test_transfer_boundary_exact_balance_and_one_cent_over(client, api_url):
    """Boundary: 12800.01 -> 422 insufficient funds; exactly 12800.00 -> 201 (savings becomes 0)."""
    over = client.post(f"{api_url}/transfers", json={**TRANSFER, "amount": 12800.01})
    assert over.status_code == 422
    assert over.json()["error"] == "Insufficient funds. Available balance: $12,800.00."
    exact = client.post(f"{api_url}/transfers", json={**TRANSFER, "amount": 12800.00})
    assert exact.status_code == 201
    assert client.get(f"{api_url}/accounts/acc-savings-1").json()["balance"] == 0


@pytest.mark.tc("API-14")
def test_transfer_unknown_account_404_and_missing_field_400(client, api_url):
    """Unknown account id -> 404; missing to_account -> 400 'Please select a To account.'"""
    r404 = client.post(f"{api_url}/transfers", json={**TRANSFER, "to_account": "acc-ghost"})
    r400 = client.post(f"{api_url}/transfers", json={"from_account": "acc-savings-1", "amount": 10})
    assert r404.status_code == 404
    assert r400.status_code == 400 and r400.json()["error"] == "Please select a To account."


@pytest.mark.tc("API-15")
def test_transfer_sub_cent_amount_rejected(client, api_url):
    """Boundary: 0.001 must be rejected with 400 (spec for DEF-03)."""
    r = client.post(f"{api_url}/transfers", json={**TRANSFER, "amount": 0.001})
    assert r.status_code == 400


@pytest.mark.tc("API-16")
def test_frozen_user_transfer_forbidden(api_url):
    """frozen_user -> POST /api/transfers 403 and balances unchanged."""
    s = login(api_url, "frozen_user")
    r = s.post(f"{api_url}/transfers", json=TRANSFER)
    assert r.status_code == 403 and "frozen" in r.json()["error"]
    assert s.get(f"{api_url}/accounts").json()["netWorth"] == 17050.00


@pytest.mark.tc("API-17")
def test_transactions_filter_and_pagination(client, api_url):
    """GET /api/transactions?type=debit&size=5 -> only debits, page metadata consistent."""
    r = client.get(f"{api_url}/transactions", params={"type": "debit", "size": 5})
    body = r.json()
    assert r.status_code == 200
    assert all(t["amount"] < 0 for t in body["items"])
    assert body["total"] == 6 and body["pages"] == 2 and len(body["items"]) == 5


@pytest.mark.tc("API-18")
@pytest.mark.parametrize("params", [{"type": "refund"}, {"size": 0}, {"size": 101}, {"page": "two"}])
def test_transactions_invalid_query_params_400(client, api_url, params):
    """Unsupported type, size out of 1..100, non-integer page -> 400."""
    assert client.get(f"{api_url}/transactions", params=params).status_code == 400


@pytest.mark.tc("API-19")
def test_payee_crud_create_list_delete(client, api_url):
    """POST /api/payees -> 201 + Location; it appears in GET; DELETE -> 204; second DELETE -> 404."""
    new = {"name": "Nusrat Jahan", "bankName": "Dutch-Bangla Bank",
           "routingNumber": "021000021", "accountNumber": "12345678"}
    created = client.post(f"{api_url}/payees", json=new)
    pid = created.json()["id"]
    assert created.status_code == 201 and created.headers["Location"] == f"/api/payees/{pid}"
    assert "Nusrat Jahan" in [p["name"] for p in client.get(f"{api_url}/payees").json()["payees"]]
    assert client.delete(f"{api_url}/payees/{pid}").status_code == 204
    assert client.delete(f"{api_url}/payees/{pid}").status_code == 404


@pytest.mark.tc("API-20")
@pytest.mark.parametrize("field,value,message", [
    ("routingNumber", "12345678", "Routing number must be exactly 9 digits."),
    ("accountNumber", "1234567", "Account number must be 8–17 digits."),
    ("accountNumber", "123456789012345678", "Account number must be 8–17 digits."),
    ("name", "", "Please enter the payee name."),
])
def test_payee_validation_boundaries(client, api_url, field, value, message):
    """Payee boundary values are rejected with 400 and nothing is stored."""
    payee = {"name": "Nusrat Jahan", "bankName": "Dutch-Bangla Bank",
             "routingNumber": "021000021", "accountNumber": "12345678", field: value}
    r = client.post(f"{api_url}/payees", json=payee)
    assert r.status_code == 400 and r.json()["error"] == message
    assert len(client.get(f"{api_url}/payees").json()["payees"]) == 3


@pytest.mark.tc("API-21")
def test_bill_payment_past_date_and_bad_date_format(client, api_url):
    """Past date -> 400 'Payment date cannot be in the past.'; '15/12/2026' -> 400 format error."""
    bill = {"account_id": "acc-checking-1", "biller_id": "biller-002", "amount": 50}
    past = client.post(f"{api_url}/bills", json={**bill, "payment_date": "2020-01-01"})
    bad = client.post(f"{api_url}/bills", json={**bill, "payment_date": "15/12/2026"})
    assert past.status_code == 400 and past.json()["error"] == "Payment date cannot be in the past."
    assert bad.status_code == 400 and "YYYY-MM-DD" in bad.json()["error"]


@pytest.mark.tc("API-22")
def test_future_bill_scheduled_without_debit(client, api_url):
    """Bill for 2099-12-15 -> 201 scheduled=true and checking balance unchanged."""
    r = client.post(f"{api_url}/bills", json={"account_id": "acc-checking-1", "biller_id": "biller-002",
                                              "amount": 50, "payment_date": "2099-12-15"})
    assert r.status_code == 201 and r.json()["scheduled"] is True
    assert client.get(f"{api_url}/accounts/acc-checking-1").json()["balance"] == 4250.00


@pytest.mark.tc("API-23")
def test_loan_application_and_active_total(client, api_url):
    """POST /api/loans -> 201 pending; GET /api/loans activeTotal 39,300 -> 44,300."""
    assert client.get(f"{api_url}/loans").json()["activeTotal"] == 39300.00
    r = client.post(f"{api_url}/loans", json={"loanType": "Student", "account_id": "acc-checking-1",
                                              "amount": 5000, "termMonths": 12, "interestRate": 7.5,
                                              "purpose": "Laptop for university"})
    assert r.status_code == 201 and r.json()["status"] == "pending"
    assert client.get(f"{api_url}/loans").json()["activeTotal"] == 44300.00


@pytest.mark.tc("API-24")
@pytest.mark.parametrize("override,message", [
    ({"amount": 250000.01}, "Loan amount cannot exceed $250,000."),
    ({"interestRate": 1000}, "Interest rate cannot exceed 36%."),
    ({"loanType": "Crypto"}, "Please select a loan type."),
])
def test_loan_validation_400(client, api_url, override, message):
    """Loan over $250,000, 1000 % interest and unknown type -> 400; no loan stored."""
    loan = {"loanType": "Home", "account_id": "acc-checking-1", "amount": 15000,
            "termMonths": 36, "interestRate": 4.5, "purpose": "Roof repair", **override}
    r = client.post(f"{api_url}/loans", json=loan)
    assert r.status_code == 400 and r.json()["error"] == message
    assert len(client.get(f"{api_url}/loans").json()["loans"]) == 6


@pytest.mark.tc("API-25")
def test_wrong_method_405_with_allow_header(client, api_url):
    """DELETE /api/accounts -> 405 with an Allow header listing GET."""
    r = client.delete(f"{api_url}/accounts")
    assert r.status_code == 405 and "GET" in r.headers["Allow"]


@pytest.mark.tc("API-26")
def test_security_and_cache_headers(client, api_url):
    """Responses carry X-Content-Type-Options: nosniff and Cache-Control: no-store (banking data)."""
    r = client.get(f"{api_url}/accounts")
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert r.headers["Cache-Control"] == "no-store"
