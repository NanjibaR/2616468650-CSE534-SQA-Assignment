"""In-memory ledger: accounts, transactions, loans and the read-side queries
(net worth, loan totals, filtering, sorting, pagination, running balance)."""
from __future__ import annotations

import copy
import math
from dataclasses import dataclass, field
from datetime import date

from .dates import Clock
from .money import parse_amount, round_money
from .refs import RefGenerator
from . import validators as v

ACTIVE_LOAN_STATUSES = {"pending", "approved"}


class ValidationError(ValueError):
    """Raised when a request breaks a business rule. str(err) is the UI message."""


@dataclass
class Account:
    id: str
    name: str
    type: str
    number: str
    balance: float

    @property
    def is_overdrawn(self) -> bool:
        return self.balance < 0


@dataclass
class Bank:
    accounts: dict[str, Account]
    transactions: list[dict] = field(default_factory=list)
    loans: list[dict] = field(default_factory=list)
    payees: list[dict] = field(default_factory=list)
    status: str = "active"
    clock: Clock = field(default_factory=Clock)
    refs: RefGenerator = field(default_factory=RefGenerator)
    scheduled_bills: list[dict] = field(default_factory=list)

    # ------------------------------------------------------------------ commands
    def _next_txn_id(self) -> str:
        return f"txn-{1000 + len(self.transactions) + 1}"

    def transfer(self, from_id: str, to_id: str, amount, memo: str = "") -> dict:
        balances = {k: a.balance for k, a in self.accounts.items()}
        error = v.validate_transfer(from_id, to_id, amount, balances, frozen=self.status == "frozen")
        if error:
            raise ValidationError(error)
        value = float(round_money(parse_amount(amount)))
        src, dst = self.accounts[from_id], self.accounts[to_id]
        today = self.clock.today().isoformat()
        suffix = f" — {memo}" if memo else ""
        src.balance = float(round_money(src.balance - value))
        dst.balance = float(round_money(dst.balance + value))
        self.transactions.insert(0, {"id": self._next_txn_id(), "accountId": src.id, "amount": -value,
                                     "type": "debit", "category": "Transfer", "date": today,
                                     "description": f"Transfer to {dst.name}{suffix}"})
        self.transactions.insert(0, {"id": self._next_txn_id(), "accountId": dst.id, "amount": value,
                                     "type": "credit", "category": "Transfer", "date": today,
                                     "description": f"Transfer from {src.name}{suffix}"})
        return {"refId": self.refs.make("TXN", self.clock.today()), "amount": value,
                "from": src.id, "to": dst.id, "date": today, "memo": memo}

    def send_money(self, account_id: str, payee_id: str, amount, note: str = "") -> dict:
        if self.status == "frozen":
            raise ValidationError("Sending money is disabled while your account is frozen.")
        error = v.validate_send_money(account_id, payee_id, amount)
        if error:
            raise ValidationError(error)
        payee = next((p for p in self.payees if p["id"] == payee_id), None)
        if payee is None:
            raise ValidationError(v.MSG_SELECT_PAYEE)
        value = float(round_money(parse_amount(amount)))
        acct = self.accounts[account_id]
        if value > acct.balance:
            raise ValidationError(v.insufficient_funds_message(acct.balance))
        acct.balance = float(round_money(acct.balance - value))
        self.transactions.insert(0, {"id": self._next_txn_id(), "accountId": acct.id, "amount": -value,
                                     "type": "debit", "category": "Transfer",
                                     "date": self.clock.today().isoformat(),
                                     "description": f"Send Money — {payee['name']}"})
        return {"refId": self.refs.make("SND", self.clock.today()), "amount": value, "payee": payee["name"]}

    def pay_bill(self, account_id: str, biller: dict | None, amount, payment_date: date | None = None) -> dict:
        today = self.clock.today()
        error = v.validate_bill_payment(account_id, biller and biller.get("id"), amount, payment_date, today)
        if error:
            raise ValidationError(error)
        value = float(round_money(parse_amount(amount)))
        when = payment_date or today
        result = {"refId": self.refs.make("BILL", today), "amount": value, "biller": biller["name"],
                  "paymentDate": when.isoformat(), "scheduled": when > today}
        if when > today:                 # future payments are queued, not debited
            self.scheduled_bills.append(result)
        else:
            acct = self.accounts[account_id]
            acct.balance = float(round_money(acct.balance - value))
            self.transactions.insert(0, {"id": self._next_txn_id(), "accountId": acct.id, "amount": -value,
                                         "type": "debit", "category": "Utilities",
                                         "date": today.isoformat(), "description": biller["name"]})
        return result

    def apply_loan(self, loan_type, account_id, amount, term, rate, purpose) -> dict:
        error = v.validate_loan(loan_type, account_id, amount, term, rate, purpose)
        if error:
            raise ValidationError(error)
        today = self.clock.today()
        loan = {"id": f"loan-{len(self.loans) + 1}", "refId": self.refs.make("LOAN", today),
                "loanType": loan_type, "amount": float(parse_amount(amount)), "termMonths": term,
                "interestRate": float(parse_amount(rate)), "purpose": purpose.strip(),
                "status": "pending", "date": today.isoformat()}
        self.loans.insert(0, loan)
        return loan

    def add_payee(self, name, bank, routing, account_number) -> dict:
        error = v.validate_payee(name, bank, routing, account_number)
        if error:
            raise ValidationError(error)
        payee = {"id": f"payee-{len(self.payees) + 1:03d}", "name": name.strip(), "bankName": bank.strip(),
                 "routingNumber": routing, "accountNumber": account_number}
        self.payees.append(payee)
        return payee

    def snapshot(self) -> "Bank":
        return copy.deepcopy(self)

    # ------------------------------------------------------------------ queries
    def net_worth(self) -> float:
        return float(round_money(sum(a.balance for a in self.accounts.values())))

    def active_loan_total(self) -> float:
        return active_loan_total(self.loans)


def active_loan_total(loans: list[dict]) -> float:
    """'Total (Active/Pending)' row of the loan history table."""
    return float(round_money(sum(l["amount"] for l in loans if l["status"] in ACTIVE_LOAN_STATUSES)))


def filter_transactions(txns: list[dict], query: str = "", txn_type: str = "all",
                        account_id: str = "all") -> list[dict]:
    q = (query or "").strip().lower()
    out = []
    for t in txns:
        if q and q not in t["description"].lower():
            continue
        if txn_type == "credit" and t["amount"] < 0:
            continue
        if txn_type == "debit" and t["amount"] >= 0:
            continue
        if account_id != "all" and t["accountId"] != account_id:
            continue
        out.append(t)
    return out


def sort_transactions(txns: list[dict], key: str = "date", descending: bool = True) -> list[dict]:
    return sorted(txns, key=lambda t: (t[key], t["id"]), reverse=descending)


@dataclass(frozen=True)
class Page:
    items: list
    page: int
    pages: int
    total: int

    @property
    def info(self) -> str:
        """'Showing 1–10 of 21' (en dash, as in the app)."""
        if self.total == 0:
            return "No transactions"
        start = (self.page - 1) * 10 + 1
        return f"Showing {start}–{start + len(self.items) - 1} of {self.total}"


def paginate(items: list, page: int = 1, size: int = 10) -> Page:
    if size <= 0:
        raise ValueError("page size must be positive")
    pages = max(1, math.ceil(len(items) / size))
    page = min(max(1, page), pages)
    start = (page - 1) * size
    return Page(items[start:start + size], page, pages, len(items))


def running_balances(txns_newest_first: list[dict], current_balance: float) -> list[float]:
    """Balance *after* each transaction, newest first (Account detail page)."""
    balances, balance = [], current_balance
    for t in txns_newest_first:
        balances.append(float(round_money(balance)))
        balance -= t["amount"]
    return balances


def unread_count(notifications: list[dict]) -> int:
    return sum(1 for n in notifications if not n.get("isRead"))


def unread_label(count: int) -> str:
    return f"{count} unread notification" + ("" if count == 1 else "s")
