"""NF-REL-01..03 Reliability (repeat a workflow, count failures/inconsistencies)
   NF-USA-01..02 Usability  (structured heuristic checks: feedback & error prevention)"""
import re

import pytest
from playwright.sync_api import expect

from config import settings
from non_functional.nf_helpers import record
from tests.pw_fixtures import read_store

pytestmark = pytest.mark.live
STD = settings.USERS["standard"]


@pytest.mark.tc("NF-REL-01")
@pytest.mark.nfr("reliability")
def test_repeated_login_logout_cycles(app):
    """10 consecutive login/logout cycles: 0 failures allowed."""
    failures = []
    for i in range(10):
        try:
            app.login.open()
            app.login.login_as(STD)
            app.dashboard.wait_loaded()
            app.shell.logout()
        except Exception as exc:          # record and continue: we want the failure count
            failures.append(f"cycle {i + 1}: {exc.__class__.__name__}")
    record("NF-REL-01", cycles=10, failures=len(failures), details=failures)
    assert not failures


@pytest.mark.tc("NF-REL-02")
@pytest.mark.nfr("reliability")
def test_repeated_transfers_produce_consistent_balances(bank):
    """5 x $10 savings->checking: balances end exactly at 4,300 / 12,750 with 10 new rows (no drift/duplicates)."""
    start_rows = len(read_store(bank.page)["transactions"][STD])
    for _ in range(5):
        bank.transfer.open()
        bank.transfer.fill("High-Yield Savings", "Everyday Checking", "10")
        bank.transfer.review()
        bank.transfer.confirm()
        expect(bank.tid("transfer-success-heading")).to_be_visible()
    store = read_store(bank.page)
    bal = {a["id"]: a["balance"] for a in store["accounts"][STD]}
    rows = len(store["transactions"][STD]) - start_rows
    record("NF-REL-02", transfers=5, final_balances=bal, new_rows=rows)
    assert bal == {"acc-checking-1": 4300, "acc-savings-1": 12750} and rows == 10


@pytest.mark.tc("NF-REL-03")
@pytest.mark.nfr("reliability")
def test_dashboard_consistent_across_reloads(bank):
    """10 reloads of the dashboard: same net worth and same 5 recent rows every time."""
    seen = set()
    for _ in range(10):
        bank.page.reload()
        expect(bank.dashboard.net_worth).to_be_visible()
        seen.add((bank.dashboard.net_worth.inner_text(),
                  tuple(bank.tid("recent-txn-description").all_inner_texts())))
    record("NF-REL-03", reloads=10, distinct_states=len(seen))
    assert len(seen) == 1, seen


@pytest.mark.tc("NF-USA-01")
@pytest.mark.nfr("usability")
def test_error_messages_are_specific_and_actionable(bank):
    """Heuristic 'help users recover from errors': each validation message names the field to fix."""
    msgs = {}
    bank.transfer.open()
    bank.transfer.review()
    msgs["transfer-empty"] = bank.transfer.error_message.inner_text()
    bank.send.open()
    bank.send.add_payee("Tanvir Hasan", "BRAC Bank", "1234", "1501234567")
    msgs["payee-routing"] = bank.tid("add-payee-error-message").inner_text()
    bank.page.keyboard.press("Escape")
    bank.bills.open()
    bank.tid("review-bill-btn").click()
    msgs["bill-empty"] = bank.bills.error_message.inner_text()
    record("NF-USA-01", messages=msgs)
    assert "From account" in msgs["transfer-empty"]
    assert "Routing number" in msgs["payee-routing"] and "9 digits" in msgs["payee-routing"]
    assert "account" in msgs["bill-empty"].lower()


@pytest.mark.tc("NF-USA-02")
@pytest.mark.nfr("usability")
def test_review_step_prevents_accidental_transfers(bank):
    """Heuristic 'error prevention': review dialog lists From/To/Amount; Cancel keeps data and moves no money."""
    bank.transfer.open()
    bank.transfer.fill("High-Yield Savings", "Everyday Checking", "75")
    bank.transfer.review()
    summary = bank.tid("transfer-confirm-summary").inner_text()
    bank.tid("cancel-confirm-transfer-btn").click()
    expect(bank.transfer.dialog).to_be_hidden()
    store = read_store(bank.page)
    record("NF-USA-02", review_summary=summary.replace("\n", " | "))
    assert all(s in summary for s in ("High-Yield Savings", "Everyday Checking", "$75.00"))
    assert {a["id"]: a["balance"] for a in store["accounts"][STD]} == {"acc-checking-1": 4250, "acc-savings-1": 12800}
    expect(bank.tid("transfer-amount-input")).to_have_value("75")
    expect(bank.page).to_have_url(re.compile("/bank/transfer$"))
