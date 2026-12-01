"""SE-01..SE-15  Functional browser tests with Selenium WebDriver (live site)."""
import re

import pytest
from selenium.webdriver.common.by import By

from config import settings
from tests.selenium.pages.bank import (BillPayPage, DashboardPage, LoanPage, LoginPage, Page,
                                       SendMoneyPage, TransferPage, tid)

pytestmark = pytest.mark.live
SAVINGS, CHECKING = "High-Yield Savings", "Everyday Checking"


@pytest.fixture
def logged_in(driver):
    LoginPage(driver).open().login_as(settings.USERS["standard"])
    DashboardPage(driver).wait_loaded()
    return driver


@pytest.mark.tc("SE-01")
def test_login_page_elements(driver):
    """Login page: title, username/password inputs, Sign In button, 7 demo credential rows."""
    page = LoginPage(driver).open()
    assert page.text("login-page-title") == "SecureBank"
    assert page.find("login-password-input").get_attribute("type") == "password"
    assert page.find("login-submit-btn").get_attribute("aria-label") == "Sign in to SecureBank"
    assert len(driver.find_elements(*tid("credential-row"))) == 7


@pytest.mark.tc("SE-02")
def test_valid_login_shows_dashboard_and_user(driver):
    """standard_user login -> /bank/dashboard, sidebar shows 'standard_user', net worth $17,050.00."""
    LoginPage(driver).open().login_as(settings.USERS["standard"])
    dash = DashboardPage(driver).wait_loaded()
    assert "standard_user" in dash.text("sidebar-user-info")
    assert dash.text("stat-card-net-worth-value") == "$17,050.00"


@pytest.mark.tc("SE-03")
def test_invalid_credentials_error(driver):
    """Unknown user 'rahim_uddin' gets the generic credentials error."""
    page = LoginPage(driver).open()
    page.login("rahim_uddin", "Rahim@1234")
    assert page.error() == "The username or password you entered is incorrect."
    assert driver.current_url.endswith("/bank/login")


@pytest.mark.tc("SE-04")
def test_locked_user_rejected(driver):
    """locked_user cannot sign in."""
    page = LoginPage(driver).open()
    page.login_as(settings.USERS["locked"])
    assert page.error() == "Your account has been suspended. Please contact support."


@pytest.mark.tc("SE-05")
def test_forgot_password_validation_and_success(driver):
    """Forgot password: 'not-an-email' -> validation error; valid email -> neutral success message."""
    page = Page(driver)
    page.path = "/bank/forgot-password"
    page.open()
    page.type("forgot-email-input", "not-an-email")
    page.click("forgot-password-submit-btn")
    page.wait.until(lambda d: "valid email" in d.find_element(By.TAG_NAME, "body").text)
    email = page.find("forgot-email-input")
    page.set_value(email, "alex.morgan@example.com")
    page.click("forgot-password-submit-btn")
    msg = page.text("forgot-password-success-msg")
    assert "If an account with that email exists" in msg


@pytest.mark.tc("SE-06")
def test_transfer_end_to_end(logged_in):
    """Multi-step workflow: $200 checking -> savings with memo, review, confirm, confirmation page."""
    page = TransferPage(logged_in).open()
    page.fill(CHECKING, SAVINGS, "200", memo="Semester fee savings")
    page.click("review-transfer-btn")
    assert "$200.00" in page.text("transfer-confirm-summary")
    page.click("confirm-transfer-btn")
    page.wait_url_endswith("/bank/transfer/confirmation")
    assert re.fullmatch(r"TXN-\d{8}-\d{4}", page.text("transfer-ref-id"))
    assert page.text("confirm-from-account") == CHECKING
    assert page.text("confirm-to-account") == SAVINGS


@pytest.mark.tc("SE-07")
def test_transfer_requires_from_account(logged_in):
    """Submitting an empty transfer form -> 'Please select a From account.'"""
    page = TransferPage(logged_in).open()
    page.click("review-transfer-btn")
    assert page.text("transfer-error-message") == "Please select a From account."


@pytest.mark.tc("SE-08")
def test_send_money_to_existing_payee(logged_in):
    """Send $75 to Priya Mehta -> 'Money Sent Successfully' and SND reference."""
    page = SendMoneyPage(logged_in).open()
    page.fill(CHECKING, "Priya Mehta", "75", note="Shared dinner")
    page.click("review-send-btn")
    page.click("confirm-send-btn")
    assert page.text("send-success-heading") == "Money Sent Successfully"
    assert page.text("confirm-amount") == "$75.00"
    assert page.text("send-ref-id").startswith("SND-")


@pytest.mark.tc("SE-09")
def test_bill_pay_rejects_past_date(logged_in):
    """Bill Pay: biller search 'water', $50, date 2020-01-01 -> 'Payment date cannot be in the past.'"""
    page = BillPayPage(logged_in).open()
    page.choose("bill-pay-from-select", "bill-pay-from-option", CHECKING)
    page.pick_biller("water")
    assert "Metro Water Utility" in page.text("biller-selected-summary")
    page.type("bill-amount-input", "50")
    page.set_date("2020-01-01")
    page.click("review-bill-btn")
    assert page.text("bill-pay-error") == "Payment date cannot be in the past."


@pytest.mark.tc("SE-10")
def test_add_payee_routing_validation(logged_in):
    """Add Payee with an 8-digit routing number -> 'Routing number must be exactly 9 digits.'"""
    page = SendMoneyPage(logged_in).open()
    page.click("add-payee-btn")
    page.type("add-payee-name-input", "Tanvir Hasan")
    page.type("add-payee-bank-input", "BRAC Bank")
    page.type("add-payee-routing-input", "12345678")
    page.type("add-payee-account-input", "1501234567")
    page.click("save-add-payee-btn")
    assert page.text("add-payee-error-message") == "Routing number must be exactly 9 digits."


@pytest.mark.tc("SE-11")
def test_mark_notification_read_updates_badge(logged_in):
    """Notifications: '2 unread' -> mark one read -> '1 unread notification' and badge shows 1."""
    page = Page(logged_in)
    page.click("sidebar-link-notifications")
    assert page.text("unread-count-text") == "2 unread notifications"
    logged_in.find_elements(*tid("mark-read-btn"))[0].click()
    page.wait_text("unread-count-text", "1 unread notification")
    assert page.text("topbar-notification-badge") == "1"


@pytest.mark.tc("SE-12")
def test_frozen_user_money_movement_disabled(driver):
    """frozen_user: banner on dashboard; Transfer page shows frozen notice and Review is disabled."""
    LoginPage(driver).open().login_as(settings.USERS["frozen"])
    dash = DashboardPage(driver).wait_loaded()
    assert "Money movement actions are disabled" in dash.text("frozen-account-banner")
    page = TransferPage(driver).open()
    assert "disabled while your account is frozen" in page.text("transfer-frozen-banner")
    assert page.find("review-transfer-btn").get_attribute("disabled") is not None


@pytest.mark.tc("SE-13")
def test_quick_action_navigation_and_theme_toggle(logged_in):
    """Dashboard 'Pay a Bill' quick action opens /bank/bill-pay; theme button toggles dark mode."""
    page = Page(logged_in)
    page.click("quick-action-bill-pay")
    page.wait_url_endswith("/bank/bill-pay")
    def is_dark(d):
        return "dark" in d.find_element(By.TAG_NAME, "html").get_attribute("class").split()

    was_dark = is_dark(logged_in)            # works whatever the OS colour scheme is
    logged_in.find_element(By.CSS_SELECTOR, "button[aria-label$=' mode']").click()
    page.wait.until(lambda d: is_dark(d) != was_dark)


@pytest.mark.tc("SE-14")
@pytest.mark.defect("DEF-02")
def test_loan_interest_rate_upper_limit(logged_in):
    """A 1000 % interest rate must be rejected before the confirmation dialog."""
    page = LoanPage(logged_in).open()
    page.fill("Personal", "5000", "12 months", "1000", CHECKING, "Laptop for university")
    page.click("review-loan-btn")
    outcome = page.wait.until(lambda d: d.find_elements(*tid("loan-confirm-dialog"))
                              or d.find_elements(*tid("apply-loan-error-message")))
    assert outcome[0].get_attribute("data-testid") == "apply-loan-error-message", \
        "1000% interest rate was accepted and reached the confirmation dialog"


@pytest.mark.tc("SE-15")
@pytest.mark.defect("DEF-03")
def test_send_money_rejects_sub_cent_amount(logged_in):
    """$0.001 must be rejected ('Please enter a valid amount.'), not shown as $0.00 for confirmation."""
    page = SendMoneyPage(logged_in).open()
    page.fill(CHECKING, "Rahul Sharma", "0.001")
    page.click("review-send-btn")
    outcome = page.wait.until(lambda d: d.find_elements(*tid("send-money-confirm-dialog"))
                              or d.find_elements(*tid("send-money-error")))
    assert outcome[0].get_attribute("data-testid") == "send-money-error", \
        f"0.001 accepted; confirm dialog shows: {outcome[0].text!r}"
    assert outcome[0].text.strip() == "Please enter a valid amount."
