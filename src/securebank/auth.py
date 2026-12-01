"""Authentication rules (mirrors the SecureBank login form)."""
from __future__ import annotations

from dataclasses import dataclass

MSG_NO_USERNAME = "Please enter your username."
MSG_NO_PASSWORD = "Please enter your password."
MSG_BAD_CREDENTIALS = "The username or password you entered is incorrect."
MSG_LOCKED = "Your account has been suspended. Please contact support."


@dataclass(frozen=True)
class User:
    username: str
    password: str
    status: str = "active"      # active | locked | frozen
    role: str = "standard"      # standard | admin
    first_name: str = ""


@dataclass(frozen=True)
class LoginResult:
    ok: bool
    error: str | None = None
    username: str | None = None


def authenticate(users: dict[str, User], username: str | None, password: str | None) -> LoginResult:
    """Validate a login attempt.

    * username is trimmed (the app accepts '  standard_user  ')
    * username is case-sensitive ('STANDARD_USER' is rejected)
    * the same generic message is used for unknown user and wrong password
      so the form does not reveal which usernames exist
    """
    name = (username or "").strip()
    if not name:
        return LoginResult(False, MSG_NO_USERNAME)
    if not password:
        return LoginResult(False, MSG_NO_PASSWORD)
    user = users.get(name)
    if user is None or user.password != password:
        return LoginResult(False, MSG_BAD_CREDENTIALS)
    if user.status == "locked":
        return LoginResult(False, MSG_LOCKED)
    return LoginResult(True, None, user.username)


def can_move_money(user: User) -> bool:
    """Frozen and locked accounts may not transfer, send or pay bills."""
    return user.status == "active"


def initials(username: str) -> str:
    """Sidebar avatar text: 'standard_user' -> 'ST'."""
    return username[:2].upper() if username else ""
