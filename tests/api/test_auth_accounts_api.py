"""API-01..API-08  Health, authentication and account endpoints."""
import pytest
import requests

from config import settings
from tests.api_fixtures import login


@pytest.mark.tc("API-01")
def test_health_endpoint(api_url):
    """GET /api/health -> 200, JSON content type, body {'status': 'ok'}."""
    r = requests.get(f"{api_url}/health", timeout=5)
    assert r.status_code == 200
    assert r.headers["Content-Type"].startswith("application/json")
    assert r.json()["status"] == "ok"


@pytest.mark.tc("API-02")
def test_login_success_returns_token(api_url):
    """POST /api/auth/login valid credentials -> 200 with a 32-char hex token."""
    r = requests.post(f"{api_url}/auth/login",
                      json={"username": "standard_user", "password": settings.DEMO_PASSWORD}, timeout=5)
    body = r.json()
    assert r.status_code == 200
    assert body["username"] == "standard_user" and len(body["token"]) == 32
    assert "password" not in r.text.lower()           # credential never echoed back


@pytest.mark.tc("API-03")
def test_login_wrong_password_401_generic_message(api_url):
    """Wrong password -> 401 with the generic message (no user enumeration)."""
    r = requests.post(f"{api_url}/auth/login", json={"username": "standard_user", "password": "x"}, timeout=5)
    assert r.status_code == 401
    assert r.json() == {"error": "The username or password you entered is incorrect."}


@pytest.mark.tc("API-04")
def test_login_locked_user_403(api_url):
    """locked_user -> 403 Forbidden with the suspension message."""
    r = requests.post(f"{api_url}/auth/login",
                      json={"username": "locked_user", "password": settings.DEMO_PASSWORD}, timeout=5)
    assert r.status_code == 403
    assert "suspended" in r.json()["error"]


@pytest.mark.tc("API-05")
@pytest.mark.parametrize("payload,message", [({}, "Please enter your username."),
                                             ({"username": "standard_user"}, "Please enter your password.")])
def test_login_missing_fields_400(api_url, payload, message):
    """Missing username/password -> 400 Bad Request with a field-specific message."""
    r = requests.post(f"{api_url}/auth/login", json=payload, timeout=5)
    assert r.status_code == 400 and r.json()["error"] == message


@pytest.mark.tc("API-06")
def test_login_malformed_json_400(api_url):
    """Malformed JSON body -> 400 'Malformed JSON body' (not a 500 crash)."""
    r = requests.post(f"{api_url}/auth/login", data="{username: standard_user",
                      headers={"Content-Type": "application/json"}, timeout=5)
    assert r.status_code == 400 and r.json()["error"] == "Malformed JSON body"


@pytest.mark.tc("API-07")
def test_accounts_require_authentication(api_url):
    """GET /api/accounts without a token -> 401; after logout the old token is rejected."""
    assert requests.get(f"{api_url}/accounts", timeout=5).status_code == 401
    s = login(api_url, "standard_user")
    assert s.get(f"{api_url}/accounts").status_code == 200
    assert s.post(f"{api_url}/auth/logout").status_code == 204
    assert s.get(f"{api_url}/accounts").status_code == 401


@pytest.mark.tc("API-08")
def test_get_accounts_schema_and_seed_balances(client, api_url):
    """GET /api/accounts -> two accounts with masked numbers and net worth 17,050.00."""
    r = client.get(f"{api_url}/accounts")
    body = r.json()
    assert r.status_code == 200
    assert {a["id"] for a in body["accounts"]} == {"acc-checking-1", "acc-savings-1"}
    for acct in body["accounts"]:
        assert set(acct) == {"id", "name", "type", "accountNumber", "balance", "isOverdrawn"}
        assert acct["accountNumber"].startswith("****") and len(acct["accountNumber"]) == 8
    assert body["netWorth"] == 17050.00


@pytest.mark.tc("API-09")
def test_get_single_account_and_404(client, api_url):
    """GET /api/accounts/acc-savings-1 -> 200; unknown id -> 404 JSON error."""
    ok = client.get(f"{api_url}/accounts/acc-savings-1")
    missing = client.get(f"{api_url}/accounts/acc-unknown-999")
    assert ok.status_code == 200 and ok.json()["balance"] == 12800.00
    assert missing.status_code == 404 and "not found" in missing.json()["error"]


@pytest.mark.tc("API-10")
def test_overdraft_user_account_flags(api_url):
    """overdraft_user: checking isOverdrawn=true with -342.18; net worth 907.82."""
    s = login(api_url, "overdraft_user")
    body = s.get(f"{api_url}/accounts").json()
    checking = next(a for a in body["accounts"] if a["id"] == "acc-checking-1")
    assert checking["balance"] == -342.18 and checking["isOverdrawn"] is True
    assert body["netWorth"] == 907.82
