"""Central configuration for the SecureBank (QA Playground) test suite.

Every value can be overridden with an environment variable so the same
suite runs on any laptop or CI machine without code changes.

The demo credentials below are the *public* test accounts printed on the
SecureBank login page (https://qaplayground.com/bank/login). They are read
from environment variables first; reports never print password values.
"""
from __future__ import annotations

import os

# --- Student details (shown in generated reports) ---------------------------
STUDENT_NAME = os.getenv("STUDENT_NAME", "Your Name")
STUDENT_ID = os.getenv("STUDENT_ID", "StudentID")
COURSE = os.getenv("COURSE", "Software Quality Assurance")

# --- Application under test -------------------------------------------------
BASE_URL = os.getenv("QA_BASE_URL", "https://qaplayground.com").rstrip("/")
BANK = f"{BASE_URL}/bank"
LOGIN_URL = f"{BANK}/login"
STORAGE_KEY = "bank-app-v4"          # localStorage key used by the app (Zustand persist)

# Timeouts (milliseconds for Playwright, seconds for Selenium)
PW_TIMEOUT_MS = int(os.getenv("PW_TIMEOUT_MS", "15000"))
SEL_TIMEOUT_S = int(os.getenv("SEL_TIMEOUT_S", "15"))

# Selenium runs headless unless SELENIUM_HEADED=1 (handy for the video recording)
SELENIUM_HEADED = os.getenv("SELENIUM_HEADED", "0") == "1"
SELENIUM_BROWSER = os.getenv("SELENIUM_BROWSER", "chrome")   # chrome | firefox | edge

# --- Public demo users (role -> username) ------------------------------------
DEMO_PASSWORD = os.getenv("BANK_PASSWORD", "bank_sauce")
ADMIN_PASSWORD = os.getenv("BANK_ADMIN_PASSWORD", "admin_sauce")

USERS = {
    "standard": "standard_user",     # full access
    "locked": "locked_user",         # account suspended - cannot log in
    "frozen": "frozen_user",         # can log in, money movement disabled
    "overdraft": "overdraft_user",   # checking balance is negative
    "slow": "slow_user",             # dashboard load delayed ~2.5 s
    "error": "error_user",           # seeded defect: wrong loan total
    "admin": "admin_user",           # admin view
}


def password_for(username: str) -> str:
    return ADMIN_PASSWORD if username == USERS["admin"] else DEMO_PASSWORD


# Seed values observed on 2026-11-27 (used as test oracles)
SEED = {
    "standard_checking": 4250.00,
    "standard_savings": 12800.00,
    "standard_net_worth": 17050.00,
    "overdraft_checking": -342.18,
    "overdraft_savings": 1250.00,
    "overdraft_net_worth": 907.82,
    "seed_transactions": 18,
    "seed_loans": 6,
    "active_loan_total": 39300.00,       # pending + approved loans
    "unread_notifications": 2,
}

# Local reference API (tests/api) host/port
API_HOST = os.getenv("API_HOST", "127.0.0.1")
API_PORT = int(os.getenv("API_PORT", "0"))   # 0 = pick a free port
