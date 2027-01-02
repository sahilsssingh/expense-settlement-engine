import pytest
from pydantic import ValidationError

from schemas import RegisterRequest


def test_short_password_is_rejected():
    with pytest.raises(ValidationError):
        RegisterRequest(
            username="asha",
            name="Asha",
            password="goa2026",
        )



def test_valid_request_is_accepted():
    request = RegisterRequest(
        username="asha",
        name="Asha",
        password="bangalore2026",
    )

    assert request.username == "asha"


def test__upper_to_lowercase_username():
    request = RegisterRequest(
        username="Asha",
        name="Asha",
        password="bangalore2026",
    )

    assert request.username == "asha"