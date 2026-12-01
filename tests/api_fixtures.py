"""Fixtures for API tests: start the SecureBank Service API in a background
thread on a free local port, and provide an authenticated requests session."""
from __future__ import annotations

import threading

import pytest
import requests
from werkzeug.serving import make_server

from config import settings
from securebank_api.app import create_app


@pytest.fixture(scope="session")
def api_url():
    server = make_server(settings.API_HOST, settings.API_PORT, create_app(), threaded=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://{settings.API_HOST}:{server.server_port}/api"
    server.shutdown()


@pytest.fixture(autouse=True)
def _fresh_data(request):
    """Every local API test starts from seed data (test isolation / clean-up)."""
    if "api_url" in request.fixturenames:
        url = request.getfixturevalue("api_url")
        requests.post(f"{url}/reset", timeout=5).raise_for_status()
    yield


def login(api_url: str, username: str) -> requests.Session:
    s = requests.Session()
    r = s.post(f"{api_url}/auth/login",
               json={"username": username, "password": settings.password_for(username)}, timeout=5)
    assert r.status_code == 200, r.text
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return s


@pytest.fixture
def client(api_url):
    """Session authenticated as standard_user."""
    return login(api_url, settings.USERS["standard"])
