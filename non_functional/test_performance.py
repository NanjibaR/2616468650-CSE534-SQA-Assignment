"""NF-PERF-01..04  Performance (page-load / response-time behaviour, NOT a load test).

Method: Navigation Timing API + wall-clock timing inside a real browser,
repeated several times; the median is compared with a documented threshold.
Thresholds (testable assumptions): page usable < 3 s, in-app navigation < 2 s
(common web-performance budgets for a dashboard app on broadband).
"""
import re
import time

import pytest
from playwright.sync_api import expect

from config import settings
from non_functional.nf_helpers import record, summary

pytestmark = [pytest.mark.live, pytest.mark.nfr("performance")]


@pytest.mark.tc("NF-PERF-01")
def test_login_page_load_time(app):
    """Login page DOMContentLoaded and load event, median of 5 cold loads < 3,000 ms."""
    dcl, load = [], []
    for _ in range(5):
        app.page.goto(settings.LOGIN_URL, wait_until="load")
        t = app.page.evaluate("() => performance.getEntriesByType('navigation')[0].toJSON()")
        dcl.append(t["domContentLoadedEventEnd"])
        load.append(t["loadEventEnd"])
        app.page.context.clear_cookies()
    record("NF-PERF-01", metric="login page timings (ms)", domContentLoaded=summary(dcl), load=summary(load),
           threshold_ms=3000)
    assert summary(load)["median"] < 3000


@pytest.mark.tc("NF-PERF-02")
def test_login_to_dashboard_ready_time(browser):
    """Time from clicking Sign In until the net-worth card is visible, median of 3 runs < 3,000 ms."""
    timings = []
    for _ in range(3):
        ctx = browser.new_context()
        page = ctx.new_page()
        page.goto(settings.LOGIN_URL)
        page.get_by_test_id("login-username-input").fill(settings.USERS["standard"])
        page.get_by_test_id("login-password-input").fill(settings.DEMO_PASSWORD)
        start = time.perf_counter()
        page.get_by_test_id("login-submit-btn").click()
        expect(page.get_by_test_id("stat-card-net-worth-value")).to_be_visible()
        timings.append((time.perf_counter() - start) * 1000)
        ctx.close()
    record("NF-PERF-02", metric="sign-in to dashboard ready (ms)", timings=summary(timings), threshold_ms=3000)
    assert summary(timings)["median"] < 3000


PAGES = ["accounts", "transfer", "send-money", "bill-pay", "transactions", "apply-loan",
         "notifications", "profile", "dashboard"]
READY = {"accounts": "accounts-table", "transfer": "transfer-form", "send-money": "send-money-form",
         "bill-pay": "bill-pay-form", "transactions": "all-transactions-table", "apply-loan": "loan-history-table",
         "notifications": "notifications-list", "profile": "profile-display",
         "dashboard": "dashboard-stat-cards"}


@pytest.mark.tc("NF-PERF-03")
def test_in_app_navigation_time_all_pages(bank):
    """Sidebar navigation to each of 9 pages until its main component is visible: every page < 2,000 ms."""
    results = {}
    for name in PAGES:
        start = time.perf_counter()
        bank.tid(f"sidebar-link-{name}").click()
        expect(bank.tid(READY[name])).to_be_visible()
        results[name] = round((time.perf_counter() - start) * 1000)
    record("NF-PERF-03", metric="client-side navigation (ms)", per_page=results, threshold_ms=2000)
    slow = {k: v for k, v in results.items() if v >= 2000}
    assert not slow, f"pages over budget: {slow}"


@pytest.mark.tc("NF-PERF-04")
def test_slow_user_dashboard_delay(app):
    """slow_user (simulated 2.5 s backend delay): dashboard must still be usable within 5,000 ms."""
    app.login.open()
    app.login.username.fill(settings.USERS["slow"])
    app.login.password.fill(settings.DEMO_PASSWORD)
    start = time.perf_counter()
    app.login.submit.click()
    expect(app.page).to_have_url(re.compile("/bank/dashboard$"))
    expect(app.dashboard.net_worth).to_be_visible(timeout=15000)
    elapsed = (time.perf_counter() - start) * 1000
    record("NF-PERF-04", metric="slow_user sign-in to dashboard (ms)", elapsed_ms=round(elapsed),
           configured_delay_ms=2500, threshold_ms=5000)
    assert elapsed < 5000
