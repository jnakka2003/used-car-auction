"""Shared pytest fixtures (docs/04 section 9).

Tests run against a separate MySQL database named in TEST_DATABASE_URL.
Its name must end in "_test": the fixtures drop and empty its tables.
The database is created if it doesn't exist and the schema is loaded once
per test session; every test then starts from empty tables.
"""

import os

# Tests never send real email, whatever .env says: these win over .env because
# load_dotenv() never overrides a variable that is already set.
os.environ["EMAIL_BACKEND"] = "memory"
os.environ["RESEND_API_KEY"] = ""
os.environ["EMAIL_REDIRECT_TO"] = ""

import pytest  # noqa: E402
from dotenv import load_dotenv  # noqa: E402

from app import create_app  # noqa: E402
from app.config import database_settings, parse_database_url  # noqa: E402
from app.db import connect, run_sql_file  # noqa: E402

load_dotenv()

TABLES = ("BID", "AUCTION", "VEHICLE", "SYSTEM_SETTING", "CUSTOMER", "EMPLOYEE")


class RealEmailBlocked(RuntimeError):
    """Raised if any test reaches the Resend API."""


@pytest.fixture(autouse=True)
def block_real_email(monkeypatch):
    """Second guard: even a test that switches a backend to "resend" can't reach
    Resend; the call raises, which the app logs as EMAIL_FAILED."""
    import resend

    def refuse(*args, **kwargs):
        raise RealEmailBlocked("Tests must not send real email.")

    monkeypatch.setattr(resend.Emails, "send", refuse)


@pytest.fixture(scope="session")
def db_settings():
    url = os.environ.get("TEST_DATABASE_URL", "").strip()
    if not url:
        pytest.skip("TEST_DATABASE_URL is not set (see .env.example)")
    settings = parse_database_url(url)
    name = settings["database"]

    # Safety: never run destructive fixtures against the development database.
    if not name.endswith("_test"):
        pytest.exit(f"Refusing to use '{name}' for tests: the name must end in _test.")
    dev = database_settings()
    if dev and dev["host"] == settings["host"] and dev["database"] == name:
        pytest.exit("TEST_DATABASE_URL must not point at the DATABASE_URL database.")

    server = connect(settings, database=False)
    try:
        with server.cursor() as cursor:
            cursor.execute(
                f"CREATE DATABASE IF NOT EXISTS `{name}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci"
            )
    finally:
        server.close()

    conn = connect(settings)
    try:
        run_sql_file(conn, "schema.sql")
    finally:
        conn.close()
    return settings


@pytest.fixture
def conn(db_settings):
    """A connection to the test database, with every table emptied first."""
    connection = connect(db_settings)
    with connection.cursor() as cursor:
        cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
        for table in TABLES:
            cursor.execute(f"TRUNCATE TABLE {table}")
        cursor.execute("SET FOREIGN_KEY_CHECKS = 1")
    yield connection
    connection.close()


@pytest.fixture
def app(db_settings):
    from app import auth

    auth.reset_throttle()
    # The test client posts forms over plain HTTP without CSRF tokens;
    # test_auth.py turns CSRF back on to prove a missing token is rejected.
    return create_app({
        "TESTING": True, "SECRET_KEY": "test-secret", "DATABASE": db_settings,
        "WTF_CSRF_ENABLED": False, "SESSION_COOKIE_SECURE": False,
        "EMAIL_BACKEND": "memory", "RESEND_API_KEY": "", "EMAIL_REDIRECT_TO": "",
    })


@pytest.fixture
def client(app):
    return app.test_client()


# ---- Shared helpers for screen tests ----------------------------------------

def run_sql(conn, sql, params=None):
    with conn.cursor() as cursor:
        cursor.execute(sql, params)
        return cursor.lastrowid


def fetch_one(conn, sql, params=None):
    with conn.cursor() as cursor:
        cursor.execute(sql, params)
        return cursor.fetchone()


def fetch_all(conn, sql, params=None):
    with conn.cursor() as cursor:
        cursor.execute(sql, params)
        return cursor.fetchall()


def sign_in_as(client, kind, account_id):
    """Sign in by setting the session (the login form itself is tested in test_auth.py)."""
    with client.session_transaction() as session:
        session["user_type"], session["user_id"] = kind, account_id


@pytest.fixture
def seeded(conn):
    """The demo data from db/seed.sql (EmployeeIDs: 1 admin, 2 manager, 3-4 staff;
    CustomerIDs: 1 Casey, 2 Jordan, 3 Riley (kiosk), 4 Pat (inactive))."""
    run_sql_file(conn, "seed.sql")
    return conn


@pytest.fixture
def as_staff(client, seeded):
    sign_in_as(client, "employee", 3)
    return client


@pytest.fixture
def as_manager(client, seeded):
    sign_in_as(client, "employee", 2)
    return client


@pytest.fixture
def as_admin(client, seeded):
    sign_in_as(client, "employee", 1)
    return client


@pytest.fixture
def as_customer(client, seeded):
    sign_in_as(client, "customer", 1)
    return client
