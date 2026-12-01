"""NF-COMP-01..05  Compatibility: the same workflow on three browser engines and
two viewport sizes. Requires `python -m playwright install` (chromium, firefox, webkit)."""
import re

import pytest
from playwright.sync_api import expect

from config import settings
from non_functional.nf_helpers import record
from tests.playwright.pages.bank import BankApp

pytestmark = [pytest.mark.live, pytest.mark.nfr("compatibility")]


def login_and_transfer(page):
    app = BankApp(page)
    app.login.open()
    app.login.login_as(settings.USERS["standard"])
    app.dashboard.wait_loaded()
    expect(app.dashboard.net_worth).to_have_text("$17,050.00")
    app.transfer.open()
    app.transfer.fill("High-Yield Savings", "Everyday Checking", "25")
    app.transfer.review()
    app.transfer.confirm()
    expect(app.tid("transfer-success-heading")).to_be_visible()


@pytest.mark.parametrize("engine,check", [
    pytest.param("chromium", "NF-COMP-01", marks=pytest.mark.tc("NF-COMP-01")),
    pytest.param("firefox", "NF-COMP-02", marks=pytest.mark.tc("NF-COMP-02")),
    pytest.param("webkit", "NF-COMP-03", marks=pytest.mark.tc("NF-COMP-03")),
])
def test_core_workflow_on_browser_engine(playwright, engine, check):
    """Login + dashboard + transfer workflow completes on Chromium, Firefox and WebKit (Safari engine)."""
    try:
        browser = getattr(playwright, engine).launch()
    except Exception as exc:                                   # engine not installed
        pytest.skip(f"{engine} not installed: run 'python -m playwright install {engine}' ({exc.__class__.__name__})")
    try:
        page = browser.new_page()
        login_and_transfer(page)
        record(check, engine=engine, version=browser.version, result="workflow completed")
    finally:
        browser.close()


@pytest.mark.tc("NF-COMP-04")
def test_mobile_viewport_navigation(browser):
    """375x812 (iPhone-size): hamburger menu is shown, opens navigation, Transfer page is reachable."""
    ctx = browser.new_context(viewport={"width": 375, "height": 812}, is_mobile=True, has_touch=True)
    page = ctx.new_page()
    app = BankApp(page)
    app.login.open()
    app.login.login_as(settings.USERS["standard"])
    app.dashboard.wait_loaded()
    menu = app.tid("mobile-menu-btn")
    expect(menu).to_be_visible()
    menu.click()
    app.tid("mobile-menu-overlay").get_by_test_id("sidebar-link-transfer").click()
    expect(page).to_have_url(re.compile("/bank/transfer$"))
    overflow = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
    record("NF-COMP-04", viewport="375x812", horizontal_overflow_px=overflow)
    ctx.close()
    assert overflow <= 1, f"page scrolls horizontally by {overflow}px on mobile"


@pytest.mark.tc("NF-COMP-05")
def test_tablet_viewport_forms_fit(browser):
    """768x1024 (tablet): every money-movement form fits the width (no horizontal scrolling)."""
    ctx = browser.new_context(viewport={"width": 768, "height": 1024})
    page = ctx.new_page()
    app = BankApp(page)
    app.login.open()
    app.login.login_as(settings.USERS["standard"])
    app.dashboard.wait_loaded()
    overflow = {}
    for path, ready in (("transfer", "transfer-form"), ("send-money", "send-money-form"),
                        ("bill-pay", "bill-pay-form"), ("transactions", "all-transactions-table")):
        page.goto(f"{settings.BANK}/{path}")
        expect(app.tid(ready)).to_be_visible()
        overflow[path] = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
    record("NF-COMP-05", viewport="768x1024", horizontal_overflow_px=overflow)
    ctx.close()
    assert all(v <= 1 for v in overflow.values()), overflow
