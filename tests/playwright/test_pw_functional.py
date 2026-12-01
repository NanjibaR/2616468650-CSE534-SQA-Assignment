"""PW-01..PW-15  Functional browser tests with Playwright (live site).

Run headed for the video:   pytest tests/playwright -v --headed --slowmo 300
"""
import re

import pytest
from playwright.sync_api import expect

from config import settings
from tests.pw_fixtures import read_store

pytestmark = pytest.mark.live
SAVINGS, CHECKING = "High-Yield Savings", "Everyday Checking"


@pytest.mark.tc("PW-01")
def test_login_page_renders_form_and_test_credentials(app):
    """Login page shows the SecureBank title, the sign-in form and 7 demo accounts."""
    app.login.open()
    expect(app.tid("login-page-title")).to_have_text("SecureBank")
    expect(app.login.username).to_have_attribute("placeholder", "Enter username")
    expect(app.login.password).to_have_attribute("type", "password")
    expect(app.tid("credential-row")).to_have_count(7)
    expect(app.tid("forgot-password-link")).to_have_attribute("href", "/bank/forgot-password")


@pytest.mark.tc("PW-02")
def test_valid_login_opens_personal_dashboard(app):
    """standard_user lands on the dashboard: 'Welcome back, Alex' and net worth $17,050.00."""
    app.login.open()
    app.login.login_as(settings.USERS["standard"])
    app.dashboard.wait_loaded()
    expect(app.tid("dashboard-welcome-message")).to_contain_text("Welcome back, Alex")
    expect(app.dashboard.net_worth).to_have_text("$17,050.00")
    expect(app.dashboard.recent_rows).to_have_count(5)


@pytest.mark.tc("PW-03")
def test_wrong_password_is_rejected(app):
    """Wrong password shows the generic error banner and stays on /bank/login."""
    app.login.open()
    app.login.login("standard_user", "Wrong#Pass123")
    expect(app.login.error_message).to_have_text("The username or password you entered is incorrect.")
    expect(app.tid("login-error-banner")).to_have_attribute("role", "alert")
    expect(app.page).to_have_url(re.compile("/bank/login$"))


@pytest.mark.tc("PW-04")
def test_required_field_validation_on_login(app):
    """Empty submit -> username message; username only -> password message."""
    app.login.open()
    app.login.submit.click()
    expect(app.login.error_message).to_have_text("Please enter your username.")
    app.login.username.fill("standard_user")
    app.login.submit.click()
    expect(app.login.error_message).to_have_text("Please enter your password.")


@pytest.mark.tc("PW-05")
def test_locked_user_cannot_sign_in(app):
    """locked_user sees 'Your account has been suspended. Please contact support.'"""
    app.login.open()
    app.login.login_as(settings.USERS["locked"])
    expect(app.login.error_message).to_have_text("Your account has been suspended. Please contact support.")
    expect(app.page).to_have_url(re.compile("/bank/login$"))


@pytest.mark.tc("PW-06")
def test_show_password_toggle(app):
    """The eye button reveals the password and its label changes to 'Hide password'."""
    app.login.open()
    app.login.password.fill("Dhaka#2026")
    app.page.get_by_role("button", name="Show password").click()
    expect(app.login.password).to_have_attribute("type", "text")
    expect(app.page.get_by_role("button", name="Hide password")).to_be_visible()


@pytest.mark.tc("PW-07")
def test_transfer_workflow_savings_to_checking(bank):
    """Multi-step workflow: fill form -> review dialog -> confirm -> confirmation page -> Accounts page."""
    bank.shell.go("transfer")
    bank.transfer.fill(SAVINGS, CHECKING, "150", memo="Eid shopping fund")
    bank.transfer.review()
    expect(bank.transfer.dialog).to_contain_text("$150.00")
    bank.transfer.confirm()
    expect(bank.page).to_have_url(re.compile("/bank/transfer/confirmation$"))
    expect(bank.tid("transfer-ref-id")).to_have_text(re.compile(r"TXN-\d{8}-\d{4}"))
    expect(bank.tid("confirm-amount")).to_have_text("$150.00")
    expect(bank.tid("confirm-memo")).to_have_text("Eid shopping fund")
    bank.shell.go("accounts")
    expect(bank.tid("account-row-balance").first).to_have_text("$4,400.00")
    expect(bank.tid("account-row-balance").nth(1)).to_have_text("$12,650.00")


@pytest.mark.tc("PW-08")
def test_transfer_negative_amount_and_insufficient_funds(bank):
    """Amount 0 -> 'Please enter a valid amount.'; $99,999 -> 'Insufficient funds...' after confirm."""
    bank.transfer.open()
    bank.transfer.fill(SAVINGS, CHECKING, "0")
    bank.transfer.review()
    expect(bank.transfer.error_message).to_have_text("Please enter a valid amount.")
    bank.tid("transfer-amount-input").fill("99999")
    bank.transfer.review()
    bank.transfer.confirm()
    expect(bank.transfer.error_message).to_have_text("Insufficient funds. Available balance: $12,800.00.")


@pytest.mark.tc("PW-09")
def test_add_new_payee_then_send_money(bank):
    """Multi-step: add payee 'Nusrat Jahan' (Dutch-Bangla Bank) and send her $40."""
    bank.send.open()
    bank.send.add_payee("Nusrat Jahan", "Dutch-Bangla Bank", "021000021", "20501234567")
    expect(bank.tid("add-payee-dialog")).to_be_hidden()
    bank.send.fill(CHECKING, "Nusrat Jahan", "40", note="Birthday gift")
    bank.send.review()
    expect(bank.tid("send-confirm-summary")).to_contain_text("Nusrat Jahan")
    bank.send.confirm()
    expect(bank.tid("send-success-heading")).to_have_text("Money Sent Successfully")
    expect(bank.tid("confirm-to-payee")).to_have_text("Nusrat Jahan")
    expect(bank.tid("send-ref-id")).to_have_text(re.compile(r"SND-\d{8}-\d{4}"))


@pytest.mark.tc("PW-10")
def test_schedule_future_bill_payment(bank):
    """Pay Metro Water Utility $50 on 2027-01-15 -> 'Payment Scheduled'."""
    bank.bills.open()
    bank.bills.fill(CHECKING, "water", "50", date="2027-01-15", memo="December water bill")
    bank.bills.review()
    expect(bank.tid("bill-confirm-summary")).to_contain_text("Metro Water Utility")
    bank.bills.confirm()
    expect(bank.tid("bill-pay-success-heading")).to_have_text("Payment Scheduled")
    expect(bank.tid("confirm-payment-date")).to_have_text("Jan 15, 2027")


@pytest.mark.tc("PW-11")
def test_apply_for_student_loan(bank):
    """Student loan $5,000 / 12 months / 7.5 % -> confirmation with LOAN reference, row added to history."""
    bank.loans.open()
    bank.loans.open_form()
    bank.loans.fill("Student", "5000", "12 months", "7.5", CHECKING, "Tuition fee — Spring 2027")
    bank.loans.review()
    expect(bank.tid("loan-confirm-dialog")).to_contain_text("$5,000.00")
    bank.loans.confirm()
    expect(bank.tid("loan-success-heading")).to_have_text("Application Submitted")
    ref = bank.tid("loan-ref-id").inner_text()
    assert re.fullmatch(r"LOAN-\d{8}-\d{4}", ref)
    bank.loans.open()
    expect(bank.tid("loan-history-row").first).to_contain_text(ref)


@pytest.mark.tc("PW-12")
def test_transactions_search_and_filters(bank):
    """Search 'uber' -> 1 row; 'zzzz' -> empty-state message; Credits -> only '+' amounts."""
    bank.transactions.open()
    bank.transactions.search("uber")
    expect(bank.transactions.rows).to_have_count(1)
    bank.transactions.search("zzzz")
    expect(bank.tid("no-all-transactions-message")).to_have_text("No transactions match your filters.")
    bank.transactions.search("")
    bank.transactions.type_filter("Credits")
    amounts = bank.tid("all-txn-amount").all_inner_texts()
    assert amounts and all(a.startswith("+") for a in amounts)


@pytest.mark.tc("PW-13")
def test_logout_and_route_protection(bank):
    """Logout returns to /bank/login; opening /bank/accounts afterwards redirects to login."""
    bank.shell.logout()
    bank.page.goto(settings.BANK + "/accounts")
    expect(bank.page).to_have_url(re.compile("/bank/login$"))
    assert read_store(bank.page).get("currentUsername") is None


@pytest.mark.tc("PW-14")
@pytest.mark.defect("DEF-01")
def test_error_user_loan_total_matches_rows(app):
    """'Total (Active/Pending)' must equal the sum of pending+approved loans ($39,300.00)."""
    app.login.open()
    app.login.login_as(settings.USERS["error"])
    app.dashboard.wait_loaded()
    app.loans.open()
    expect(app.loans.total).to_have_text("$39,300.00")


@pytest.mark.tc("PW-15")
@pytest.mark.defect("DEF-04")
def test_profile_rejects_empty_first_name(bank):
    """Saving the profile with an empty First Name must show a validation error, not success."""
    bank.profile.open()
    bank.profile.edit(first_name="")
    outcome = bank.tid("profile-save-success").or_(bank.tid("profile-error"))
    expect(outcome).to_be_visible()                     # wait for whichever message appears
    assert outcome.get_attribute("data-testid") == "profile-error", \
        f"empty first name accepted: {outcome.inner_text()!r}"
