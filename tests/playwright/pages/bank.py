"""Playwright page objects for SecureBank.

Locators use the app's stable data-testid hooks (Playwright's get_by_test_id).
Dropdowns are Base-UI selects: click the trigger, then click the option whose
testid belongs to that dropdown (e.g. 'transfer-to-option') filtered by text.
"""
from __future__ import annotations

import re

from playwright.sync_api import Locator, Page, expect

from config import settings


class BasePage:
    path = "/bank/dashboard"

    def __init__(self, page: Page):
        self.page = page

    def tid(self, test_id: str) -> Locator:
        return self.page.get_by_test_id(test_id)

    def open(self):
        self.page.goto(settings.BASE_URL + self.path)
        return self

    def choose(self, trigger: str, option: str, text: str):
        self.tid(trigger).click()
        self.tid(option).filter(has_text=text).first.click()
        expect(self.tid(option).first).to_be_hidden()      # wait for the popup to close

    def error(self, test_id: str) -> Locator:
        return self.tid(test_id)


class LoginPage(BasePage):
    path = "/bank/login"

    @property
    def username(self):
        return self.tid("login-username-input")

    @property
    def password(self):
        return self.tid("login-password-input")

    @property
    def submit(self):
        return self.tid("login-submit-btn")

    @property
    def error_message(self):
        return self.tid("login-error-message")

    def login(self, username: str, password: str):
        self.username.fill(username)
        self.password.fill(password)
        self.submit.click()

    def login_as(self, username: str):
        self.login(username, settings.password_for(username))


class Shell(BasePage):
    def go(self, name: str):
        """name: dashboard, accounts, transfer, send-money, bill-pay, transactions, apply-loan, notifications, profile"""
        self.tid(f"sidebar-link-{name}").click()
        expect(self.page).to_have_url(re.compile(f"/bank/{name}$"))

    def logout(self):
        self.tid("topbar-logout-btn").click()
        expect(self.page).to_have_url(re.compile("/bank/login$"))

    @property
    def badge(self):
        return self.tid("topbar-notification-badge")


class DashboardPage(BasePage):
    path = "/bank/dashboard"

    def wait_loaded(self):
        expect(self.page).to_have_url(re.compile("/bank/dashboard$"))
        expect(self.tid("dashboard-welcome-message")).to_be_visible()
        return self

    @property
    def net_worth(self):
        return self.tid("stat-card-net-worth-value")

    @property
    def recent_rows(self):
        return self.tid("recent-txn-row")


class TransferPage(BasePage):
    path = "/bank/transfer"

    def fill(self, from_name: str | None, to_name: str | None, amount: str = "", memo: str = ""):
        if from_name:
            self.choose("transfer-from-select", "transfer-from-option", from_name)
        if to_name:
            self.choose("transfer-to-select", "transfer-to-option", to_name)
        if amount:
            self.tid("transfer-amount-input").fill(amount)
        if memo:
            self.page.locator("input[name='transfer_memo_field']").fill(memo)

    def review(self):
        self.tid("review-transfer-btn").click()

    def confirm(self):
        self.tid("confirm-transfer-btn").click()

    @property
    def dialog(self):
        return self.tid("transfer-confirm-dialog")

    @property
    def error_message(self):
        return self.tid("transfer-error-message")


class SendMoneyPage(BasePage):
    path = "/bank/send-money"

    def add_payee(self, name: str, bank: str, routing: str, account: str):
        self.tid("add-payee-btn").click()
        expect(self.tid("add-payee-dialog")).to_be_visible()
        self.tid("add-payee-name-input").fill(name)
        self.tid("add-payee-bank-input").fill(bank)
        self.tid("add-payee-routing-input").fill(routing)
        self.tid("add-payee-account-input").fill(account)
        self.tid("save-add-payee-btn").click()

    def fill(self, from_name: str | None, payee: str | None, amount: str = "", note: str = ""):
        if from_name:
            self.choose("send-from-account-select", "send-from-option", from_name)
        if payee:
            self.choose("payee-select", "payee-select-option", payee)
        if amount:
            self.tid("send-amount-input").fill(amount)
        if note:
            self.tid("send-note-input").fill(note)

    def review(self):
        self.tid("review-send-btn").click()

    def confirm(self):
        self.tid("confirm-send-btn").click()

    @property
    def error_message(self):
        return self.tid("send-money-error")


class BillPayPage(BasePage):
    path = "/bank/bill-pay"

    def fill(self, from_name: str | None, biller_search: str | None, amount: str = "", date: str = "", memo=""):
        if from_name:
            self.choose("bill-pay-from-select", "bill-pay-from-option", from_name)
        if biller_search:
            self.tid("biller-search-input").fill(biller_search)
            self.tid("biller-option").first.click()
            expect(self.tid("biller-selected-summary")).to_be_visible()
        if amount:
            self.tid("bill-amount-input").fill(amount)
        if date:
            self.tid("bill-payment-date-input").fill(date)
        if memo:
            self.tid("bill-memo-input").fill(memo)

    def review(self):
        self.tid("review-bill-btn").click()

    def confirm(self):
        self.tid("confirm-bill-btn").click()

    @property
    def error_message(self):
        return self.tid("bill-pay-error")


class LoanPage(BasePage):
    path = "/bank/apply-loan"

    def open_form(self):
        self.tid("open-apply-loan-btn").click()
        expect(self.tid("apply-loan-dialog")).to_be_visible()

    def fill(self, loan_type="", amount="", term="", rate="", account="", purpose=""):
        if loan_type:
            self.choose("loan-type-select", "loan-type-option", loan_type)
        if amount:
            self.tid("loan-amount-input").fill(amount)
        if term:
            self.choose("loan-term-select", "loan-term-option", term)
        if rate:
            self.tid("loan-interest-rate-input").fill(rate)
        if account:
            self.choose("loan-account-select", "loan-account-option", account)
        if purpose:
            self.page.locator("textarea[name='loan_purpose_field']").fill(purpose)

    def review(self):
        self.tid("review-loan-btn").click()

    def confirm(self):
        self.tid("confirm-loan-btn").click()

    @property
    def error_message(self):
        return self.tid("apply-loan-error-message")

    @property
    def total(self):
        return self.tid("loan-history-total-value")


class TransactionsPage(BasePage):
    path = "/bank/transactions"

    def search(self, text: str):
        self.tid("all-txn-search-input").fill(text)

    def type_filter(self, label: str):
        self.tid("all-txn-type-filter").get_by_role("button", name=label).click()

    @property
    def rows(self):
        return self.tid("all-txn-row")


class ProfilePage(BasePage):
    path = "/bank/profile"

    def edit(self, **fields):
        self.tid("edit-profile-btn").click()
        for key, value in fields.items():
            self.tid(f"profile-{key.replace('_', '-')}-input").fill(value)
        self.tid("save-profile-btn").click()


class BankApp:
    """Facade giving tests one object with every page."""

    def __init__(self, page: Page):
        self.page = page
        self.login = LoginPage(page)
        self.shell = Shell(page)
        self.dashboard = DashboardPage(page)
        self.transfer = TransferPage(page)
        self.send = SendMoneyPage(page)
        self.bills = BillPayPage(page)
        self.loans = LoanPage(page)
        self.transactions = TransactionsPage(page)
        self.profile = ProfilePage(page)

    def tid(self, test_id: str) -> Locator:
        return self.page.get_by_test_id(test_id)
