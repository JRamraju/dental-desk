"""Staff password creation policy, shared by setup, user creation and invites."""
import pytest

from app.core.auth.service import validate_password_strength


@pytest.mark.parametrize("password", ["Abcd123!", "LongerPass2027@", "A1!" + "b" * 69])
def test_valid_password(password):
    assert validate_password_strength(password)[0]


@pytest.mark.parametrize("password", [
    "Abc123!", "abcd123!", "ABCD123!", "Abcdefg!", "Abcd1234",
    "Abcd123 ", "A1!" + "b" * 70, "A1!" + "é" * 35,
])
def test_invalid_password(password):
    assert not validate_password_strength(password)[0]
