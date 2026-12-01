"""Seed data identical to the live app's defaults (observed 2026-11-27)."""
from __future__ import annotations

from .auth import User
from .ledger import Account, Bank


def demo_users(password: str = "bank_sauce", admin_password: str = "admin_sauce") -> dict[str, User]:
    return {
        "standard_user": User("standard_user", password, "active", "standard", "Alex"),
        "locked_user": User("locked_user", password, "locked", "standard", "Sam"),
        "frozen_user": User("frozen_user", password, "frozen", "standard", "Jordan"),
        "overdraft_user": User("overdraft_user", password, "active", "standard", "Casey"),
        "slow_user": User("slow_user", password, "active", "standard", "Morgan"),
        "error_user": User("error_user", password, "active", "standard", "Riley"),
        "admin_user": User("admin_user", admin_password, "active", "admin", "Admin"),
    }


SEED_LOANS = [
    {"id": "loan-seed-1", "refId": "LOAN-20260615-1000", "loanType": "Home", "amount": 15000.0, "status": "pending", "date": "2026-06-15"},
    {"id": "loan-seed-2", "refId": "LOAN-20260528-1001", "loanType": "Auto", "amount": 9800.0, "status": "approved", "date": "2026-05-28"},
    {"id": "loan-seed-3", "refId": "LOAN-20260507-1002", "loanType": "Personal", "amount": 2500.0, "status": "pending", "date": "2026-05-07"},
    {"id": "loan-seed-4", "refId": "LOAN-20260419-1003", "loanType": "Student", "amount": 12000.0, "status": "approved", "date": "2026-04-19"},
    {"id": "loan-seed-5", "refId": "LOAN-20260402-1004", "loanType": "Home", "amount": 45000.0, "status": "closed", "date": "2026-04-02"},
    {"id": "loan-seed-6", "refId": "LOAN-20260311-1005", "loanType": "Personal", "amount": 5000.0, "status": "closed", "date": "2026-03-11"},
]

SEED_PAYEES = [
    {"id": "payee-001", "name": "Rahul Sharma", "bankName": "Chase Bank", "routingNumber": "021000021", "accountNumber": "123456789"},
    {"id": "payee-002", "name": "Priya Mehta", "bankName": "Bank of America", "routingNumber": "026009593", "accountNumber": "987654321"},
    {"id": "payee-003", "name": "Amit Verma", "bankName": "Wells Fargo", "routingNumber": "071000013", "accountNumber": "456789123"},
]

SEED_BILLERS = [
    {"id": "biller-001", "name": "City Electric Co.", "referenceNumber": "ACC-0042"},
    {"id": "biller-002", "name": "Metro Water Utility", "referenceNumber": "ACC-7731"},
    {"id": "biller-003", "name": "FastNet Internet", "referenceNumber": "ACC-2219"},
    {"id": "biller-004", "name": "Pacific Gas & Power", "referenceNumber": "ACC-3345"},
    {"id": "biller-005", "name": "Skyline Cable TV", "referenceNumber": "ACC-5567"},
    {"id": "biller-006", "name": "Verizon Wireless", "referenceNumber": "ACC-8890"},
    {"id": "biller-007", "name": "SafeGuard Insurance", "referenceNumber": "ACC-1123"},
]

SEED_TRANSACTIONS = [
    {"id": "txn-1001", "accountId": "acc-checking-1", "date": "2026-06-22", "description": "Direct Deposit — ACME Corp", "category": "Income", "amount": 3200.00, "type": "credit"},
    {"id": "txn-1002", "accountId": "acc-checking-1", "date": "2026-06-21", "description": "Whole Foods Market", "category": "Groceries", "amount": -87.43, "type": "debit"},
    {"id": "txn-1003", "accountId": "acc-checking-1", "date": "2026-06-20", "description": "City Electric Co.", "category": "Utilities", "amount": -124.50, "type": "debit"},
    {"id": "txn-1004", "accountId": "acc-savings-1", "date": "2026-06-20", "description": "Interest Payment", "category": "Income", "amount": 42.67, "type": "credit"},
    {"id": "txn-1005", "accountId": "acc-checking-1", "date": "2026-06-19", "description": "Amazon.com", "category": "Shopping", "amount": -56.99, "type": "debit"},
    {"id": "txn-1006", "accountId": "acc-checking-1", "date": "2026-06-18", "description": "Uber", "category": "Transport", "amount": -18.75, "type": "debit"},
    {"id": "txn-1007", "accountId": "acc-checking-1", "date": "2026-06-17", "description": "Blue Bottle Coffee", "category": "Dining", "amount": -12.50, "type": "debit"},
    {"id": "txn-1008", "accountId": "acc-checking-1", "date": "2026-06-16", "description": "CVS Pharmacy", "category": "Health", "amount": -34.20, "type": "debit"},
]


def standard_bank(**kwargs) -> Bank:
    accounts = {
        "acc-checking-1": Account("acc-checking-1", "Everyday Checking", "Checking", "****4321", 4250.00),
        "acc-savings-1": Account("acc-savings-1", "High-Yield Savings", "Savings", "****8765", 12800.00),
    }
    return Bank(accounts=accounts, transactions=[dict(t) for t in SEED_TRANSACTIONS],
                loans=[dict(l) for l in SEED_LOANS], payees=[dict(p) for p in SEED_PAYEES], **kwargs)


def overdraft_bank(**kwargs) -> Bank:
    accounts = {
        "acc-checking-1": Account("acc-checking-1", "Everyday Checking", "Checking", "****4321", -342.18),
        "acc-savings-1": Account("acc-savings-1", "Emergency Savings", "Savings", "****8765", 1250.00),
    }
    return Bank(accounts=accounts, payees=[dict(p) for p in SEED_PAYEES], **kwargs)
