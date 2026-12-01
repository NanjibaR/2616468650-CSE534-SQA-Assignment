"""INT-05..INT-18  Integration of the live application's layers (Playwright):

    UI forms  ->  client data store (localStorage 'bank-app-v4')  ->  other pages
                                     ^
                          securebank reference model (oracle)

Each test performs an action in one component and verifies the effect in
another one (the persisted store, a different page, or the oracle).
"""
import re
from datetime import date

import pytest
from playwright.sync_api import expect

from config import settings
from securebank.ledger import active_loan_total
from securebank.money import format_currency
from tests.playwright.pages.bank import BankApp
from tests.pw_fixtures import read_store

pytestmark = pytest.mark.live
SAVINGS, CHECKING = "High-Yield Savings", "Everyday Checking"
STD = settings.USERS["standard"]


def balances(store, user=STD):
    return {a["id"]: a["balance"] for a in store["accounts"][user]}


def do_transfer(bank, src, dst, amount, memo=""):
    bank.transfer.open()
    bank.transfer.fill(src, dst, amount, memo)
    bank.transfer.review()
    bank.transfer.confirm()


@pytest.mark.tc("INT-05")
def test_ui_transfer_is_persisted_in_store(bank):
    """UI transfer -> store: balances 12,650 / 4,400, two new transactions, same reference as the UI shows."""
    before = len(read_store(bank.page)["transactions"][STD])
    do_transfer(bank, SAVINGS, CHECKING, "150", "Eid shopping fund")
    ui_ref = bank.tid("transfer-ref-id").inner_text()
    store = read_store(bank.page)
    assert balances(store) == {"acc-checking-1": 4400, "acc-savings-1": 12650}
    assert len(store["transactions"][STD]) == before + 2
    assert store["lastTransferResult"]["refId"] == ui_ref


@pytest.mark.tc("INT-06")
def test_transfer_propagates_to_accounts_transactions_and_dashboard(bank):
    """Transfer -> Accounts page balances, Transactions page top rows, Dashboard net worth (unchanged)."""
    do_transfer(bank, CHECKING, SAVINGS, "250", "Hostel rent")
    bank.shell.go("accounts")
    expect(bank.tid("account-row-balance").first).to_have_text("$4,000.00")
    expect(bank.tid("account-row-balance").nth(1)).to_have_text("$13,050.00")
    bank.shell.go("transactions")
    top = bank.tid("all-txn-description")
    expect(top.first).to_contain_text("Hostel rent")
    expect(top.nth(1)).to_contain_text("Hostel rent")
    bank.shell.go("dashboard")
    expect(bank.dashboard.net_worth).to_have_text("$17,050.00")


@pytest.mark.tc("INT-07")
def test_send_money_shows_in_dashboard_recent_transactions(bank):
    """Send Money page -> store -> Dashboard 'Recent Transactions' first row."""
    bank.send.open()
    bank.send.fill(CHECKING, "Priya Mehta", "60")
    bank.send.review()
    bank.send.confirm()
    expect(bank.tid("send-success-heading")).to_be_visible()

    # Navigate to Dashboard using the main navigation
    bank.shell.go("dashboard")
    bank.dashboard.wait_loaded()

    # Verify that the transaction was saved and displayed
    expect(bank.tid("recent-txn-description").first).to_have_text("Send Money — Priya Mehta")
    assert balances(read_store(bank.page))["acc-checking-1"] == 4190


@pytest.mark.tc("INT-08")
def test_future_bill_does_not_touch_balance_or_history(bank):
    """Scheduled bill -> store balance unchanged and no new transaction row."""
    before = read_store(bank.page)
    bank.bills.open()
    bank.bills.fill(CHECKING, "electric", "124.50", date="2027-02-01")
    bank.bills.review()
    bank.bills.confirm()
    expect(bank.tid("bill-pay-success-heading")).to_have_text("Payment Scheduled")
    after = read_store(bank.page)
    assert balances(after) == balances(before)
    assert len(after["transactions"][STD]) == len(before["transactions"][STD])
    assert after["lastBillPayResult"]["paymentDate"] == "2027-02-01"


@pytest.mark.tc("INT-09")
def test_loan_application_updates_history_and_total(bank):
    """Loan dialog -> store loanApplications -> history table and 'Total (Active/Pending)' (+$5,000)."""
    bank.loans.open()
    expect(bank.loans.total).to_have_text("$39,300.00")
    bank.loans.open_form()
    bank.loans.fill("Personal", "5000", "24 months", "9", CHECKING, "Wedding expenses")
    bank.loans.review()
    bank.loans.confirm()
    expect(bank.tid("loan-success-heading")).to_be_visible()
    loans = read_store(bank.page)["loanApplications"][STD]
    assert len(loans) == settings.SEED["seed_loans"] + 1
    bank.loans.open()
    expect(bank.loans.total).to_have_text(format_currency(active_loan_total(loans)))   # $44,300.00


@pytest.mark.tc("INT-10")
def test_rejected_transfer_leaves_store_unchanged(bank):
    """Insufficient-funds transfer -> error shown and store byte-for-byte unchanged (no partial write)."""
    before = read_store(bank.page)
    do_transfer(bank, CHECKING, SAVINGS, "5000")
    expect(bank.transfer.error_message).to_contain_text("Insufficient funds")
    after = read_store(bank.page)
    assert after["accounts"] == before["accounts"]
    assert after["transactions"] == before["transactions"]


@pytest.mark.tc("INT-11")
def test_profile_change_persists_across_reload(bank):
    """Profile form -> store users.profile -> survives a full page reload."""
    bank.profile.open()
    bank.profile.edit(phone="+14155550199")
    expect(bank.tid("profile-save-success")).to_be_visible()
    bank.page.reload()
    expect(bank.tid("profile-phone")).to_have_text("+14155550199")
    assert read_store(bank.page)["users"][STD]["profile"]["phone"] == "+14155550199"


@pytest.mark.tc("INT-12")
def test_logout_clears_session_in_store_and_guards_routes(bank):
    """Logout button -> store.currentUsername = null -> every protected route redirects to login."""
    assert read_store(bank.page)["currentUsername"] == STD
    bank.shell.logout()
    assert read_store(bank.page)["currentUsername"] is None
    for route in ("dashboard", "transfer", "profile"):
        bank.page.goto(f"{settings.BANK}/{route}")
        expect(bank.page).to_have_url(re.compile("/bank/login$"))


@pytest.mark.tc("INT-13")
def test_session_lives_in_browser_storage_only(bank, browser):
    """Same context after reload stays logged in; a NEW context (fresh storage) must log in again."""
    bank.page.reload()
    expect(bank.tid("dashboard-welcome-message")).to_be_visible()
    other = browser.new_context()
    page2 = other.new_page()
    page2.goto(settings.BANK + "/dashboard")
    expect(page2).to_have_url(re.compile("/bank/login$"))
    other.close()


@pytest.mark.tc("INT-14")
def test_mark_all_notifications_read_updates_store_and_badge(bank):
    """Notifications page -> store isRead flags -> top-bar badge disappears on every page."""
    bank.shell.go("notifications")
    expect(bank.shell.badge).to_have_text("2")
    bank.tid("mark-all-read-btn").click()
    expect(bank.shell.badge).to_have_count(0)
    assert all(n["isRead"] for n in read_store(bank.page)["notifications"][STD])
    bank.shell.go("dashboard")
    expect(bank.shell.badge).to_have_count(0)


@pytest.mark.tc("INT-15")
def test_reset_data_restores_seed_after_changes(bank):
    """Transfer -> Profile 'Reset All My Data' -> store and Accounts page back to seed values."""
    do_transfer(bank, SAVINGS, CHECKING, "500")
    bank.profile.open()
    bank.tid("reset-data-btn").click()
    bank.tid("confirm-reset-btn").click()
    expect(bank.tid("reset-data-dialog")).to_be_hidden()
    assert balances(read_store(bank.page)) == {"acc-checking-1": 4250, "acc-savings-1": 12800}
    bank.shell.go("accounts")
    expect(bank.tid("account-row-balance").first).to_have_text("$4,250.00")


@pytest.mark.tc("INT-16")
@pytest.mark.defect("DEF-06")
def test_bill_pay_default_date_uses_customer_local_date(browser):
    """Browser clock fixed at 2026-12-01 20:00 UTC = 02:00 on 2 Dec in Dhaka.
    Bill Pay's default/minimum date must be the customer's date 2026-12-02 (app uses UTC -> DEF-06)."""
    context = browser.new_context(timezone_id="Asia/Dhaka")
    page = context.new_page()
    page.clock.set_fixed_time("2026-12-01T20:00:00Z")
    app = BankApp(page)
    app.login.open()
    app.login.login_as(STD)
    app.dashboard.wait_loaded()
    app.bills.open()
    field = app.tid("bill-payment-date-input")
    expect(field).to_be_visible()
    shown, minimum = field.input_value(), field.get_attribute("min")
    context.close()
    expected = date(2026, 12, 2).isoformat()
    assert (shown, minimum) == (expected, expected), f"app shows {shown} (min {minimum}); customer date is {expected}"


@pytest.mark.tc("INT-17")
@pytest.mark.parametrize("user,expected", [("standard_user", "$17,050.00"), ("overdraft_user", "$907.82")])
def test_dashboard_net_worth_equals_sum_of_stored_accounts(app, user, expected):
    """Dashboard 'Total Net Worth' == sum of account balances in the store == oracle value."""
    app.login.open()
    app.login.login_as(user)
    app.dashboard.wait_loaded()
    expect(app.dashboard.net_worth).to_have_text(expected)
    stored = sum(a["balance"] for a in read_store(app.page)["accounts"][user])
    assert format_currency(stored) == expected


@pytest.mark.tc("INT-18")
@pytest.mark.defect("DEF-01")
def test_error_user_loan_total_vs_oracle(app):
    """error_user: UI 'Total (Active/Pending)' must equal the oracle computed from the stored loans."""
    app.login.open()
    app.login.login_as(settings.USERS["error"])
    app.dashboard.wait_loaded()
    app.loans.open()
    loans = read_store(app.page)["loanApplications"][settings.USERS["error"]]
    expect(app.loans.total).to_have_text(format_currency(active_loan_total(loans)))
