"""SecureBank Service API - a local REST service layer for API testing.

Why this exists: the QA Playground SecureBank front-end keeps all data in
the browser (localStorage) and exposes no JSON API. The assignment allows
"multiple application sources", so this Flask service exposes the *same*
business rules (package `securebank`) over HTTP. API tests exercise it with
`requests`; the live site's real HTTP interface is tested separately in
tests/api/test_live_site_http.py.

Run it manually:  python src/securebank_api/app.py   (http://127.0.0.1:5005)

Endpoint summary
  GET    /api/health
  POST   /api/auth/login            {username, password} -> {token}
  POST   /api/auth/logout
  GET    /api/accounts
  GET    /api/accounts/<id>
  POST   /api/transfers             {from_account, to_account, amount, memo?}
  POST   /api/send-money            {account_id, payee_id, amount, note?}
  GET    /api/transactions?type=&q=&account=&page=&size=
  GET    /api/payees     POST /api/payees     DELETE /api/payees/<id>
  POST   /api/bills                 {account_id, biller_id, amount, payment_date?}
  GET    /api/loans      POST /api/loans
  POST   /api/reset
"""
from __future__ import annotations

import secrets
import sys
from datetime import date
from pathlib import Path

from flask import Flask, g, jsonify, request

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # allow `python -m` from src/

from securebank import auth  # noqa: E402
from securebank.dates import Clock  # noqa: E402
from securebank.ledger import ValidationError, filter_transactions, paginate  # noqa: E402
from securebank.seed import SEED_BILLERS, demo_users, overdraft_bank, standard_bank  # noqa: E402


def _bank_for(username: str, clock: Clock):
    bank = overdraft_bank(clock=clock) if username == "overdraft_user" else standard_bank(clock=clock)
    if username == "frozen_user":
        bank.status = "frozen"
    return bank


def create_app(clock: Clock | None = None) -> Flask:
    app = Flask(__name__)
    app.config["JSON_SORT_KEYS"] = False
    state = {"users": demo_users(), "banks": {}, "tokens": {}, "clock": clock or Clock()}

    def reset_state():
        state["banks"] = {u: _bank_for(u, state["clock"]) for u in state["users"]}
        state["tokens"].clear()

    reset_state()

    # ---------------------------------------------------------------- helpers
    def error(message: str, status: int):
        return jsonify({"error": message}), status

    def body():
        if not request.data:
            return {}
        data = request.get_json(silent=True)
        if data is None or not isinstance(data, dict):
            raise ValueError("Malformed JSON body")
        return data

    @app.before_request
    def authenticate_request():
        public = {"/api/health", "/api/auth/login", "/api/reset"}
        if request.path in public or not request.path.startswith("/api/"):
            return None
        header = request.headers.get("Authorization", "")
        token = header.removeprefix("Bearer ").strip()
        username = state["tokens"].get(token)
        if not username:
            return error("Authentication required", 401)
        g.username = username
        g.bank = state["banks"][username]
        return None

    @app.after_request
    def security_headers(resp):
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["Cache-Control"] = "no-store"
        return resp

    @app.errorhandler(ValueError)
    def bad_json(exc):
        return error(str(exc), 400)

    @app.errorhandler(404)
    def not_found(_):
        return error("Resource not found", 404)

    @app.errorhandler(405)
    def not_allowed(exc):
        resp = jsonify({"error": "Method not allowed"})
        resp.status_code = 405
        resp.headers["Allow"] = ", ".join(sorted(exc.valid_methods or []))
        return resp

    # ---------------------------------------------------------------- routes
    @app.get("/api/health")
    def health():
        return jsonify({"status": "ok", "service": "securebank-api", "version": "1.0.0"})

    @app.post("/api/auth/login")
    def login():
        data = body()
        result = auth.authenticate(state["users"], data.get("username"), data.get("password"))
        if not result.ok:
            status = 403 if result.error == auth.MSG_LOCKED else (400 if "enter your" in result.error else 401)
            return error(result.error, status)
        token = secrets.token_hex(16)
        state["tokens"][token] = result.username
        return jsonify({"token": token, "username": result.username,
                        "status": state["users"][result.username].status}), 200

    @app.post("/api/auth/logout")
    def logout():
        token = request.headers.get("Authorization", "").removeprefix("Bearer ").strip()
        state["tokens"].pop(token, None)
        return "", 204

    def account_json(a):
        return {"id": a.id, "name": a.name, "type": a.type, "accountNumber": a.number,
                "balance": a.balance, "isOverdrawn": a.is_overdrawn}

    @app.get("/api/accounts")
    def accounts():
        bank = g.bank
        return jsonify({"accounts": [account_json(a) for a in bank.accounts.values()],
                        "netWorth": bank.net_worth()})

    @app.get("/api/accounts/<account_id>")
    def account(account_id):
        acct = g.bank.accounts.get(account_id)
        if acct is None:
            return error(f"Account {account_id} not found", 404)
        return jsonify(account_json(acct))

    @app.post("/api/transfers")
    def transfer():
        data = body()
        bank = g.bank
        if bank.status == "frozen":
            return error("Transfers are disabled while your account is frozen.", 403)
        for key in ("from_account", "to_account"):
            if data.get(key) and data[key] not in bank.accounts:
                return error(f"Account {data[key]} not found", 404)
        try:
            result = bank.transfer(data.get("from_account"), data.get("to_account"),
                                   data.get("amount"), data.get("memo", ""))
        except ValidationError as exc:
            status = 422 if str(exc).startswith("Insufficient funds") else 400
            return error(str(exc), status)
        return jsonify(result), 201

    @app.post("/api/send-money")
    def send_money():
        data = body()
        bank = g.bank
        if bank.status == "frozen":
            return error("Sending money is disabled while your account is frozen.", 403)
        try:
            result = bank.send_money(data.get("account_id"), data.get("payee_id"),
                                     data.get("amount"), data.get("note", ""))
        except ValidationError as exc:
            status = 422 if str(exc).startswith("Insufficient funds") else 400
            return error(str(exc), status)
        return jsonify(result), 201

    @app.get("/api/transactions")
    def transactions():
        args = request.args
        try:
            page = int(args.get("page", 1))
            size = int(args.get("size", 10))
        except ValueError:
            return error("page and size must be integers", 400)
        if size < 1 or size > 100:
            return error("size must be between 1 and 100", 400)
        txn_type = args.get("type", "all")
        if txn_type not in ("all", "credit", "debit"):
            return error("type must be one of all, credit, debit", 400)
        items = filter_transactions(g.bank.transactions, args.get("q", ""), txn_type, args.get("account", "all"))
        p = paginate(items, page, size)
        return jsonify({"items": p.items, "page": p.page, "pages": p.pages, "total": p.total})

    @app.get("/api/payees")
    def payees():
        return jsonify({"payees": g.bank.payees})

    @app.post("/api/payees")
    def add_payee():
        data = body()
        try:
            payee = g.bank.add_payee(data.get("name"), data.get("bankName"),
                                     str(data.get("routingNumber", "")), str(data.get("accountNumber", "")))
        except ValidationError as exc:
            return error(str(exc), 400)
        resp = jsonify(payee)
        resp.status_code = 201
        resp.headers["Location"] = f"/api/payees/{payee['id']}"
        return resp

    @app.delete("/api/payees/<payee_id>")
    def delete_payee(payee_id):
        bank = g.bank
        before = len(bank.payees)
        bank.payees = [p for p in bank.payees if p["id"] != payee_id]
        if len(bank.payees) == before:
            return error(f"Payee {payee_id} not found", 404)
        return "", 204

    @app.post("/api/bills")
    def pay_bill():
        data = body()
        biller = next((b for b in SEED_BILLERS if b["id"] == data.get("biller_id")), None)
        when = None
        if data.get("payment_date"):
            try:
                when = date.fromisoformat(data["payment_date"])
            except (TypeError, ValueError):
                return error("payment_date must be YYYY-MM-DD", 400)
        try:
            result = g.bank.pay_bill(data.get("account_id"), biller, data.get("amount"), when)
        except ValidationError as exc:
            return error(str(exc), 400)
        return jsonify(result), 201

    @app.get("/api/loans")
    def loans():
        bank = g.bank
        return jsonify({"loans": bank.loans, "activeTotal": bank.active_loan_total()})

    @app.post("/api/loans")
    def apply_loan():
        data = body()
        try:
            loan = g.bank.apply_loan(data.get("loanType"), data.get("account_id"), data.get("amount"),
                                     data.get("termMonths"), data.get("interestRate"), data.get("purpose"))
        except ValidationError as exc:
            return error(str(exc), 400)
        return jsonify(loan), 201

    @app.post("/api/reset")
    def reset():
        reset_state()
        return jsonify({"status": "reset"})

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5005, debug=False)
