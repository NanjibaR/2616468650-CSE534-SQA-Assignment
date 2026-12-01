"""Shared Playwright fixtures (registered as a plugin from the root conftest).

Used by tests/playwright, tests/integration and non_functional.
Each test gets a brand-new browser context = empty localStorage, so the app
starts from its seed data and tests never depend on each other.
"""
from __future__ import annotations

import json

import pytest
from playwright.sync_api import Page, expect

from config import settings
from conftest import failed, shot_path
from tests.playwright.pages.bank import BankApp

expect.set_options(timeout=settings.PW_TIMEOUT_MS)


@pytest.fixture
def app(page: Page, request) -> BankApp:
    """Page-object facade on a fresh page (not logged in)."""
    page.set_default_timeout(settings.PW_TIMEOUT_MS)
    yield BankApp(page)
    if failed(request):
        try:
            page.screenshot(path=str(shot_path(request, "playwright")), full_page=True)
        except Exception:
            pass


@pytest.fixture
def bank(app: BankApp) -> BankApp:
    """Logged in as standard_user and on the dashboard."""
    app.login.open()
    app.login.login_as(settings.USERS["standard"])
    app.dashboard.wait_loaded()
    return app


def read_store(page: Page) -> dict:
    """The app persists all data in localStorage['bank-app-v4'] (its data layer)."""
    raw = page.evaluate(f"() => localStorage.getItem('{settings.STORAGE_KEY}')")
    return json.loads(raw)["state"] if raw else {}
