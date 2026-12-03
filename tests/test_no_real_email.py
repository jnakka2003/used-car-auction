"""Guard: the test suite can never send real email (Resend)."""

import os

import pytest

from app import create_app


def test_test_app_uses_memory_backend(app):
    assert app.config["EMAIL_BACKEND"] == "memory"
    assert not app.config["RESEND_API_KEY"] and not app.config["EMAIL_REDIRECT_TO"]


def test_any_app_built_in_tests_uses_memory_backend(db_settings):
    # Tests that call create_app() themselves read the environment, which conftest forces.
    assert os.environ["EMAIL_BACKEND"] == "memory"
    assert create_app({"SECRET_KEY": "x", "DATABASE": db_settings}).config["EMAIL_BACKEND"] == "memory"


def test_resend_api_is_blocked():
    import resend
    from conftest import RealEmailBlocked

    with pytest.raises(RealEmailBlocked):
        resend.Emails.send({"to": ["x@example.test"]})
