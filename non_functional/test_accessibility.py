"""NF-A11Y-01..06  Accessibility (selected WCAG 2.1 AA criteria).

Automated scans (axe-core) find only a subset of issues; they do not prove
WCAG conformance. They are combined with manual-style keyboard checks.
"""
import re

import pytest
from axe_playwright_python.sync_playwright import Axe
from playwright.sync_api import expect

from config import settings
from non_functional.nf_helpers import RESULTS, record

pytestmark = [pytest.mark.live, pytest.mark.nfr("accessibility")]
BLOCKING = {"critical", "serious"}


def scan(page, check_id):
    results = Axe().run(page)
    violations = results.response["violations"]
    (RESULTS / f"{check_id}-axe-report.txt").write_text(results.generate_report(), encoding="utf-8")
    summary = [{"id": v["id"], "impact": v["impact"], "nodes": len(v["nodes"]), "help": v["help"]}
               for v in violations]
    record(check_id, tool="axe-core", url=page.url, violations=summary)
    return [v for v in summary if v["impact"] in BLOCKING]


@pytest.mark.tc("NF-A11Y-01")
def test_axe_scan_login_page(app):
    """axe-core scan of /bank/login: no critical or serious violations."""
    app.login.open()
    expect(app.login.username).to_be_visible()
    blocking = scan(app.page, "NF-A11Y-01")
    assert not blocking, blocking


@pytest.mark.tc("NF-A11Y-02")
def test_axe_scan_transfer_page(bank):
    """axe-core scan of the authenticated Transfer page: no critical or serious violations."""
    bank.shell.go("transfer")
    expect(bank.tid("transfer-form")).to_be_visible()
    blocking = scan(bank.page, "NF-A11Y-02")
    assert not blocking, blocking


@pytest.mark.tc("NF-A11Y-03")
def test_keyboard_only_login(app):
    """WCAG 2.1.1 Keyboard: reach username, password and Sign In with Tab and submit with Enter."""
    app.login.open()
    expect(app.login.username).to_be_visible()
    page = app.page
    order = []
    for _ in range(12):                                     # walk the tab order
        page.keyboard.press("Tab")
        order.append(page.evaluate("() => document.activeElement.id || document.activeElement.dataset.testid || document.activeElement.tagName"))
        if order[-1] == "login-username":
            break
    assert "login-username" in order, f"username not reachable by Tab: {order}"
    page.keyboard.type(settings.USERS["standard"])
    page.keyboard.press("Tab")
    assert page.evaluate("() => document.activeElement.id") == "login-password"
    page.keyboard.type(settings.DEMO_PASSWORD)
    page.keyboard.press("Enter")
    expect(page).to_have_url(re.compile("/bank/dashboard$"))
    record("NF-A11Y-03", tab_order_until_username=order, result="login completed with keyboard only")


@pytest.mark.tc("NF-A11Y-04")
def test_form_fields_have_accessible_names(bank):
    """WCAG 1.3.1 / 4.1.2: every visible input on Transfer, Send Money and Profile has a label or aria-label."""
    missing = {}
    for name in ("transfer", "send-money", "profile"):
        bank.shell.go(name)
        bank.page.wait_for_timeout(500)
        unnamed = bank.page.evaluate("""() => [...document.querySelectorAll('main input:not([type=hidden]), main textarea')]
            .filter(el => el.offsetParent !== null)
            .filter(el => !(el.labels && el.labels.length) && !el.getAttribute('aria-label')
                          && !el.getAttribute('aria-labelledby'))
            .map(el => el.id || el.name || el.dataset.testid)""")
        if unnamed:
            missing[name] = unnamed
    record("NF-A11Y-04", unlabeled_inputs=missing)
    assert not missing, missing


@pytest.mark.tc("NF-A11Y-05")
def test_icon_buttons_named_and_errors_announced(app):
    """WCAG 4.1.2/4.1.3: icon-only buttons have names; the login error banner uses role='alert'."""
    app.login.open()
    expect(app.page.get_by_role("button", name="Show password")).to_be_visible()
    app.login.submit.click()
    expect(app.tid("login-error-banner")).to_have_attribute("role", "alert")
    app.login.login_as(settings.USERS["standard"])
    app.dashboard.wait_loaded()
    unnamed = app.page.evaluate("""() => [...document.querySelectorAll('button')]
        .filter(b => b.offsetParent !== null && !b.innerText.trim()
                     && !b.getAttribute('aria-label') && !b.getAttribute('title'))
        .map(b => b.outerHTML.slice(0, 80))""")
    record("NF-A11Y-05", unnamed_icon_buttons=unnamed)
    assert not unnamed, unnamed


@pytest.mark.tc("NF-A11Y-06")
def test_skip_link_and_language(bank):
    """WCAG 2.4.1 / 3.1.1: first Tab stop is 'Skip to content'; <html lang='en'>."""
    bank.page.reload()
    expect(bank.dashboard.net_worth).to_be_visible()
    bank.page.keyboard.press("Tab")
    first = bank.page.evaluate("() => document.activeElement.innerText.trim()")
    lang = bank.page.evaluate("() => document.documentElement.lang")
    record("NF-A11Y-06", first_tab_stop=first, html_lang=lang)
    assert first == "Skip to content"
    assert lang == "en"
