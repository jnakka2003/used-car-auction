"""T-35 to T-38: registration, kiosk channel, logins and role-based access."""

import pytest
from flask import Blueprint
from werkzeug.security import check_password_hash, generate_password_hash

from app import create_app
from app.auth import admin_required, customer_required, manager_required, staff_required

PASSWORD = "correct-horse-1"

VALID = {
    "FirstName": "Casey", "LastName": "O'Neil", "EmailAddress": "  Casey@Example.TEST ",
    "PhoneNumber": "(603) 555-0111", "Password": PASSWORD, "ConfirmPassword": PASSWORD,
    "AcceptTerms": "1",
}


def run(conn, sql, params=None):
    with conn.cursor() as cursor:
        cursor.execute(sql, params)
        return cursor.lastrowid


def one(conn, sql, params=None):
    with conn.cursor() as cursor:
        cursor.execute(sql, params)
        return cursor.fetchone()


def add_customer(conn, email="bidder@example.test", active=1):
    return run(conn, """INSERT INTO CUSTOMER (FirstName, LastName, EmailAddress, PhoneNumber, PasswordHash,
                        TermsAcceptedAt, RegistrationChannel, IsActive)
                        VALUES ('Jordan', 'Lee', %s, '6035550112', %s, UTC_TIMESTAMP(6), 'Online', %s)""",
               (email, generate_password_hash(PASSWORD), active))


def add_employee(conn, email, role, active=1):
    return run(conn, """INSERT INTO EMPLOYEE (FirstName, LastName, WorkEmail, RoleCode, PasswordHash, IsActive)
                        VALUES ('Sam', 'Rivera', %s, %s, %s, %s)""",
               (email, role, generate_password_hash(PASSWORD), active))


def text(response):
    return response.get_data(as_text=True)


# ---- T-35 Registration -------------------------------------------------------

def test_register_creates_customer_and_signs_in(client, conn):
    response = client.post("/register", data=VALID)
    assert response.status_code == 302 and response.headers["Location"] == "/"
    row = one(conn, "SELECT * FROM CUSTOMER")
    assert row["EmailAddress"] == "casey@example.test"          # trimmed, lower-cased
    assert row["PhoneNumber"] == "6035550111"                    # digits only
    assert row["LastName"] == "O'Neil"
    assert row["RegistrationChannel"] == "Online"
    assert row["TermsAcceptedAt"] is not None
    assert row["PasswordHash"] != PASSWORD and check_password_hash(row["PasswordHash"], PASSWORD)
    home = text(client.get("/"))
    assert f"Your account #{row['CustomerID']} is ready (casey@example.test)" in home
    assert "Log out" in home


@pytest.mark.parametrize("changes, field, expected", [
    ({"FirstName": ""}, "FirstName", "Enter your first name."),
    ({"LastName": "R2-D2"}, "LastName", "Last name can use letters, spaces, hyphens and apostrophes only."),
    ({"FirstName": "A" * 51}, "FirstName", "First name must be 50 characters or fewer."),
    ({"EmailAddress": ""}, "EmailAddress", "Enter your email address."),
    ({"EmailAddress": "casey@"}, "EmailAddress", "Enter an email address like name@example.com."),
    ({"PhoneNumber": ""}, "PhoneNumber", "Enter your phone number."),
    ({"PhoneNumber": "555-0111"}, "PhoneNumber", "Phone number must be 10 to 15 digits."),
    ({"Password": "short", "ConfirmPassword": "short"}, "Password", "Password must be at least 10 characters."),
    ({"ConfirmPassword": "something-else"}, "ConfirmPassword", "Passwords don&#39;t match."),
    ({"AcceptTerms": ""}, "AcceptTerms", "You must accept the bidder terms to register."),
])
def test_register_validation_messages(client, conn, changes, field, expected):
    response = client.post("/register", data={**VALID, **changes})
    html = text(response)
    assert response.status_code == 400
    assert expected in html
    assert f'id="{field}-error"' in html                        # message sits under its field
    assert 'id="error-summary"' in html                         # and in the summary
    assert one(conn, "SELECT COUNT(*) AS n FROM CUSTOMER")["n"] == 0


def test_register_keeps_typed_values_but_never_the_password(client, conn):
    html = text(client.post("/register", data={**VALID, "PhoneNumber": "123"}))
    assert 'value="Casey"' in html and 'value="casey@example.test"' in html
    assert PASSWORD not in html


def test_register_duplicate_email(client, conn):
    add_customer(conn, email="casey@example.test")
    response = client.post("/register", data=VALID)
    assert response.status_code == 400
    assert "An account with this email already exists. Log in instead." in text(response)
    assert one(conn, "SELECT COUNT(*) AS n FROM CUSTOMER")["n"] == 1


# ---- T-36 Kiosk channel ------------------------------------------------------

def test_kiosk_registration(client, conn):
    page = text(client.get("/register?channel=kiosk"))
    assert "Register at the kiosk" in page and 'name="channel" value="kiosk"' in page
    response = client.post("/register?channel=kiosk", data={**VALID, "channel": "kiosk"})
    assert response.status_code == 302 and response.headers["Location"] == "/register/done"
    assert one(conn, "SELECT RegistrationChannel FROM CUSTOMER")["RegistrationChannel"] == "Kiosk"
    done = text(client.get("/register/done"))
    assert "You&#39;re registered, Casey." in done or "You're registered, Casey." in done
    # The shared kiosk is never left signed in.
    assert "Log out" not in done
    # The confirmation shows once; a refresh goes back to a blank kiosk form.
    assert client.get("/register/done").headers["Location"].startswith("/register?channel=kiosk")


def test_unknown_channel_is_online(client, conn):
    client.post("/register", data={**VALID, "channel": "phone"})
    assert one(conn, "SELECT RegistrationChannel FROM CUSTOMER")["RegistrationChannel"] == "Online"


# ---- T-37 Login --------------------------------------------------------------

def test_customer_login_and_logout(client, conn):
    add_customer(conn)
    response = client.post("/login", data={"email": "Bidder@Example.test", "password": PASSWORD})
    # Customers land on their first screen, the live auction list.
    assert response.status_code == 302 and response.headers["Location"] == "/auctions"
    assert "Signed in as Jordan." in text(client.get("/"))
    response = client.post("/logout")
    assert response.status_code == 302
    html = text(client.get("/"))
    assert "Log out" not in html and "signed out" in html


@pytest.mark.parametrize("email, password", [
    ("bidder@example.test", "wrong-password-1"),
    ("nobody@example.test", PASSWORD),
])
def test_login_failure_is_generic(client, conn, email, password):
    add_customer(conn)
    response = client.post("/login", data={"email": email, "password": password})
    assert response.status_code == 401
    assert "Email or password is incorrect." in text(response)


def test_login_requires_both_fields(client, conn):
    assert "Enter your email and password." in text(client.post("/login", data={"email": "a@b.test"}))


def test_inactive_customer_cannot_sign_in(client, conn):
    add_customer(conn, active=0)
    response = client.post("/login", data={"email": "bidder@example.test", "password": PASSWORD})
    assert "Your account can’t sign in right now. Please contact the dealership." in text(response)


def test_inactive_employee_cannot_sign_in(client, conn):
    add_employee(conn, "old@example.test", "Sales Staff", active=0)
    response = client.post("/staff/login", data={"email": "old@example.test", "password": PASSWORD})
    assert "This account is inactive. Contact the administrator." in text(response)


def test_customer_and_staff_logins_use_separate_tables(client, conn):
    add_customer(conn, email="same@example.test")
    response = client.post("/staff/login", data={"email": "same@example.test", "password": PASSWORD})
    assert "Email or password is incorrect." in text(response)


def test_staff_login_follows_safe_next_only(client, conn):
    add_employee(conn, "staff@example.test", "Sales Staff")
    ok = client.post("/staff/login?next=/dev/styleguide", data={"email": "staff@example.test", "password": PASSWORD})
    assert ok.headers["Location"] == "/dev/styleguide"
    client.post("/logout")
    evil = client.post("/staff/login?next=https://evil.example/", data={"email": "staff@example.test", "password": PASSWORD})
    # Never the outside site; staff land on their first screen instead.
    assert evil.headers["Location"] == "/staff/vehicles"


def test_login_throttle_after_ten_failures(client, conn):
    add_customer(conn)
    for _ in range(10):
        client.post("/login", data={"email": "bidder@example.test", "password": "wrong-password-1"})
    response = client.post("/login", data={"email": "bidder@example.test", "password": PASSWORD})
    assert "Too many sign-in attempts for this email." in text(response)


def test_deactivated_account_loses_access_at_once(client, conn):
    customer_id = add_customer(conn)
    client.post("/login", data={"email": "bidder@example.test", "password": PASSWORD})
    run(conn, "UPDATE CUSTOMER SET IsActive = 0 WHERE CustomerID = %s", (customer_id,))
    assert "Log out" not in text(client.get("/"))


def test_csrf_token_required_when_enabled(db_settings, conn):
    app = create_app({"TESTING": True, "SECRET_KEY": "x", "DATABASE": db_settings,
                      "WTF_CSRF_ENABLED": True, "SESSION_COOKIE_SECURE": False})
    client = app.test_client()
    add_customer(conn)
    response = client.post("/login", data={"email": "bidder@example.test", "password": PASSWORD})
    assert response.status_code == 302 and response.headers["Location"] == "/login"
    assert "This form expired before it was sent." in text(client.get("/login"))


# ---- T-38 Role access --------------------------------------------------------

@pytest.fixture
def guarded_client(db_settings):
    """An app with one test route per access rule (the real staff screens come later)."""
    app = create_app({"TESTING": True, "SECRET_KEY": "x", "DATABASE": db_settings,
                      "WTF_CSRF_ENABLED": False, "SESSION_COOKIE_SECURE": False})
    bp = Blueprint("guarded", __name__, url_prefix="/guarded")
    bp.add_url_rule("/customer", "customer", customer_required(lambda: "customer ok"))
    bp.add_url_rule("/staff", "staff", staff_required(lambda: "staff ok"))
    bp.add_url_rule("/manager", "manager", manager_required(lambda: "manager ok"))
    bp.add_url_rule("/admin", "admin", admin_required(lambda: "admin ok"))
    app.register_blueprint(bp)
    return app.test_client()


def sign_in(client, conn, kind, role=None):
    if kind == "customer":
        add_customer(conn)
        client.post("/login", data={"email": "bidder@example.test", "password": PASSWORD})
    else:
        email = role.lower().replace(" ", "") + "@example.test"
        add_employee(conn, email, role)
        client.post("/staff/login", data={"email": email, "password": PASSWORD})


def test_anonymous_is_sent_to_the_right_login(guarded_client, conn):
    assert guarded_client.get("/guarded/customer").headers["Location"] == "/login?next=/guarded/customer"
    assert guarded_client.get("/guarded/staff").headers["Location"] == "/staff/login?next=/guarded/staff"


@pytest.mark.parametrize("kind, role, allowed", [
    ("customer", None, {"customer"}),
    ("employee", "Sales Staff", {"staff"}),
    ("employee", "Sales Manager", {"staff", "manager"}),
    ("employee", "Administrator", {"admin"}),
])
def test_role_access(guarded_client, conn, kind, role, allowed):
    sign_in(guarded_client, conn, kind, role)
    for area in ("customer", "staff", "manager", "admin"):
        response = guarded_client.get(f"/guarded/{area}")
        if area in allowed:
            assert response.status_code == 200, (role, area)
        else:
            assert response.status_code == 403, (role, area)
            assert "You don&#39;t have access to this page" in text(response) or \
                   "You don't have access to this page" in text(response)
