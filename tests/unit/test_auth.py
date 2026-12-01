"""UT-15..UT-25  Login rules (securebank.auth)."""
import pytest

from securebank import auth
from securebank.seed import demo_users

USERS = demo_users(password="pw-demo-1", admin_password="pw-admin-1")


@pytest.mark.tc("UT-15")
def test_valid_standard_user_login():
    """standard_user with the correct password is authenticated."""
    result = auth.authenticate(USERS, "standard_user", "pw-demo-1")
    assert result.ok and result.username == "standard_user" and result.error is None


@pytest.mark.tc("UT-16")
def test_username_is_trimmed():
    """Leading/trailing spaces around the username are ignored (observed in live app)."""
    assert auth.authenticate(USERS, "  standard_user  ", "pw-demo-1").ok


@pytest.mark.tc("UT-17")
def test_username_is_case_sensitive():
    """'STANDARD_USER' is not the same account."""
    result = auth.authenticate(USERS, "STANDARD_USER", "pw-demo-1")
    assert not result.ok and result.error == auth.MSG_BAD_CREDENTIALS


@pytest.mark.tc("UT-18")
@pytest.mark.parametrize("username", ["", "   ", None])
def test_missing_username_message(username):
    """Empty username -> 'Please enter your username.' (checked before password)."""
    assert auth.authenticate(USERS, username, "").error == auth.MSG_NO_USERNAME


@pytest.mark.tc("UT-19")
def test_missing_password_message():
    """Username without password -> 'Please enter your password.'"""
    assert auth.authenticate(USERS, "standard_user", "").error == auth.MSG_NO_PASSWORD


@pytest.mark.tc("UT-20")
def test_wrong_password_and_unknown_user_share_generic_message():
    """Security: wrong password and unknown username produce the SAME message (no user enumeration)."""
    wrong_pw = auth.authenticate(USERS, "standard_user", "nope")
    unknown = auth.authenticate(USERS, "rahim_uddin", "pw-demo-1")
    assert wrong_pw.error == unknown.error == auth.MSG_BAD_CREDENTIALS


@pytest.mark.tc("UT-21")
def test_locked_user_is_rejected_with_suspension_message():
    """locked_user with the right password is refused with the suspension message."""
    result = auth.authenticate(USERS, "locked_user", "pw-demo-1")
    assert not result.ok and result.error == auth.MSG_LOCKED


@pytest.mark.tc("UT-22")
def test_locked_user_with_wrong_password_gets_generic_message():
    """The lock status is not revealed to someone who does not know the password."""
    assert auth.authenticate(USERS, "locked_user", "guess").error == auth.MSG_BAD_CREDENTIALS


@pytest.mark.tc("UT-23")
def test_frozen_user_can_login_but_cannot_move_money():
    """frozen_user logs in, but money movement is disabled."""
    assert auth.authenticate(USERS, "frozen_user", "pw-demo-1").ok
    assert auth.can_move_money(USERS["frozen_user"]) is False
    assert auth.can_move_money(USERS["standard_user"]) is True


@pytest.mark.tc("UT-24")
def test_admin_uses_its_own_password():
    """admin_user authenticates only with the admin password."""
    assert auth.authenticate(USERS, "admin_user", "pw-admin-1").ok
    assert not auth.authenticate(USERS, "admin_user", "pw-demo-1").ok


@pytest.mark.tc("UT-25")
@pytest.mark.parametrize("username,expected", [("standard_user", "ST"), ("error_user", "ER"), ("", "")])
def test_sidebar_initials(username, expected):
    """Sidebar avatar shows the first two letters in upper case ('ST')."""
    assert auth.initials(username) == expected
