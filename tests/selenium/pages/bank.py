"""Selenium page objects for SecureBank (explicit waits, data-testid locators)."""
from __future__ import annotations

from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from config import settings

# React-friendly value setter: works for date/number inputs regardless of OS locale.
_SET_VALUE_JS = """
const el = arguments[0], value = arguments[1];
const proto = el.tagName === 'TEXTAREA' ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
Object.getOwnPropertyDescriptor(proto, 'value').set.call(el, value);
el.dispatchEvent(new Event('input', {bubbles: true}));
el.dispatchEvent(new Event('change', {bubbles: true}));
"""


def tid(test_id: str):
    return By.CSS_SELECTOR, f"[data-testid='{test_id}']"


class Page:
    path = "/bank/dashboard"

    def __init__(self, driver: WebDriver):
        self.driver = driver
        self.wait = WebDriverWait(driver, settings.SEL_TIMEOUT_S)

    # --------------------------------------------------------------- helpers
    def open(self):
        self.driver.get(settings.BASE_URL + self.path)
        return self

    def find(self, test_id: str) -> WebElement:
        return self.wait.until(EC.visibility_of_element_located(tid(test_id)))

    def click(self, test_id: str):
        self.wait.until(EC.element_to_be_clickable(tid(test_id))).click()

    def type(self, test_id: str, text: str):
        el = self.find(test_id)
        el.send_keys(text)

    def set_value(self, element: WebElement, value: str):
        self.driver.execute_script(_SET_VALUE_JS, element, value)

    def text(self, test_id: str) -> str:
        return self.find(test_id).text.strip()

    def wait_text(self, test_id: str, expected: str) -> str:
        self.wait.until(EC.text_to_be_present_in_element(tid(test_id), expected))
        return self.text(test_id)

    def wait_url_endswith(self, suffix: str):
        self.wait.until(lambda d: d.current_url.rstrip("/").endswith(suffix))

    def choose(self, trigger: str, option: str, text: str):
        """Base-UI select: open the popup, click the visible option containing `text`."""
        self.click(trigger)

        def visible_option(d):
            for el in d.find_elements(*tid(option)):
                if el.is_displayed() and text in el.text:
                    return el
            return False

        self.wait.until(visible_option).click()
        self.wait.until(lambda d: not any(e.is_displayed() for e in d.find_elements(*tid(option))))


class LoginPage(Page):
    path = "/bank/login"

    def login(self, username: str, password: str):
        self.type("login-username-input", username)
        self.type("login-password-input", password)
        self.click("login-submit-btn")

    def login_as(self, username: str):
        self.login(username, settings.password_for(username))

    def error(self) -> str:
        return self.text("login-error-message")


class DashboardPage(Page):
    path = "/bank/dashboard"

    def wait_loaded(self):
        self.wait_url_endswith("/bank/dashboard")
        self.find("dashboard-welcome-message")
        return self


class TransferPage(Page):
    path = "/bank/transfer"

    def fill(self, from_name=None, to_name=None, amount="", memo=""):
        if from_name:
            self.choose("transfer-from-select", "transfer-from-option", from_name)
        if to_name:
            self.choose("transfer-to-select", "transfer-to-option", to_name)
        if amount:
            self.type("transfer-amount-input", amount)
        if memo:
            self.driver.find_element(By.NAME, "transfer_memo_field").send_keys(memo)


class SendMoneyPage(Page):
    path = "/bank/send-money"

    def fill(self, from_name=None, payee=None, amount="", note=""):
        if from_name:
            self.choose("send-from-account-select", "send-from-option", from_name)
        if payee:
            self.choose("payee-select", "payee-select-option", payee)
        if amount:
            self.type("send-amount-input", amount)
        if note:
            self.type("send-note-input", note)


class BillPayPage(Page):
    path = "/bank/bill-pay"

    def pick_biller(self, query: str):
        self.type("biller-search-input", query)
        self.click("biller-option")
        self.find("biller-selected-summary")

    def set_date(self, iso_date: str):
        self.set_value(self.find("bill-payment-date-input"), iso_date)


class LoanPage(Page):
    path = "/bank/apply-loan"

    def fill(self, loan_type, amount, term, rate, account, purpose):
        self.click("open-apply-loan-btn")
        self.find("apply-loan-dialog")
        self.choose("loan-type-select", "loan-type-option", loan_type)
        self.type("loan-amount-input", amount)
        self.choose("loan-term-select", "loan-term-option", term)
        rate_el = self.find("loan-interest-rate-input")
        self.set_value(rate_el, rate)
        self.choose("loan-account-select", "loan-account-option", account)
        self.driver.find_element(By.NAME, "loan_purpose_field").send_keys(purpose)
