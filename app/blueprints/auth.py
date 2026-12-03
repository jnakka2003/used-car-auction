"""Registration (process 1.0, UR-1), sign-in and sign-out (docs/04 sections 4.1, 5.1, 5.2)."""

from flask import (Blueprint, current_app, flash, g, redirect, render_template,
                   request, session, url_for)

from app import auth
from app.services import customers
from app.services.validators import (message, validate_email, validate_name,
                                     validate_new_password, validate_phone)
from app.templating import NAV_ITEMS

bp = Blueprint("auth", __name__)

REGISTER_LABELS = {
    "FirstName": "First name", "LastName": "Last name", "EmailAddress": "Email address",
    "PhoneNumber": "Phone number", "Password": "Password", "ConfirmPassword": "Confirm password",
    "AcceptTerms": "Bidder terms",
}


def _channel():
    """'kiosk' only when the showroom kiosk asks for it (decision D-4)."""
    value = (request.values.get("channel") or "").lower()
    return "kiosk" if value == "kiosk" else "online"


def _home_for(role):
    """Where an account lands after signing in: its first screen that exists yet."""
    for _label, endpoint in NAV_ITEMS.get(role, []):
        if endpoint in current_app.view_functions:
            return url_for(endpoint)
    return url_for("public.home")


# ---- 1.0 Register Customer ----------------------------------------------------

@bp.route("/register", methods=["GET", "POST"])
def register():
    channel = _channel()
    form, errors = {}, {}
    if request.method == "POST":
        form = {key: request.form.get(key, "") for key in
                ("FirstName", "LastName", "EmailAddress", "PhoneNumber")}
        form["FirstName"], errors["FirstName"] = validate_name(form["FirstName"], "first name")
        form["LastName"], errors["LastName"] = validate_name(form["LastName"], "last name")
        form["EmailAddress"], errors["EmailAddress"] = validate_email(form["EmailAddress"])
        form["PhoneNumber"], errors["PhoneNumber"] = validate_phone(form["PhoneNumber"])
        password, errors["Password"], errors["ConfirmPassword"] = validate_new_password(
            request.form.get("Password"), request.form.get("ConfirmPassword"))
        if not request.form.get("AcceptTerms"):
            errors["AcceptTerms"] = message("terms_required")
        errors = {k: v for k, v in errors.items() if v}

        if not errors:
            try:
                confirmation = customers.register_customer(
                    form["FirstName"], form["LastName"], form["EmailAddress"],
                    form["PhoneNumber"], password, channel)
            except customers.EmailAlreadyRegistered:
                errors["EmailAddress"] = message("email_taken")
            else:
                current_app.logger.info("CUSTOMER_REGISTERED customer=%s channel=%s",
                                        confirmation["CustomerID"], channel)
                if channel == "kiosk":
                    # A shared kiosk never stays signed in to anyone's account.
                    session["kiosk_done"] = confirmation
                    return redirect(url_for("auth.kiosk_done"))
                auth.start_session(auth.CUSTOMER, confirmation["CustomerID"])
                flash(f"Welcome, {confirmation['FirstName']}! Your account "
                      f"#{confirmation['CustomerID']} is ready ({confirmation['EmailAddress']}).",
                      "success")
                return redirect(url_for("public.home"))
    status = 400 if errors else 200
    return render_template("auth/register.html", form=form, errors=errors,
                           labels=REGISTER_LABELS, channel=channel), status


@bp.get("/register/done")
def kiosk_done():
    confirmation = session.pop("kiosk_done", None)
    if not confirmation:
        return redirect(url_for("auth.register", channel="kiosk"))
    return render_template("auth/kiosk_done.html", confirmation=confirmation)


# ---- Sign in / out --------------------------------------------------------------

def _login(kind):
    """Shared by the customer and staff login pages (the two tables never mix)."""
    is_staff = kind == auth.EMPLOYEE
    template = "auth/login.html"
    email, error = "", None
    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""
        if not email or not password:
            error = message("login_required_fields")
        elif auth.is_throttled(email):
            error = message("login_throttled")
        else:
            check = auth.check_employee if is_staff else auth.check_customer
            account, reason = check(email, password)
            if account is None:
                if reason == "failed":
                    auth.record_failure(email)
                    error = message("login_failed")
                else:
                    error = message("employee_inactive" if is_staff else "customer_inactive")
                current_app.logger.info("LOGIN_FAILED kind=%s reason=%s", kind, reason)
            else:
                auth.clear_failures(email)
                account_id = account["EmployeeID"] if is_staff else account["CustomerID"]
                auth.start_session(kind, account_id)
                role = account["RoleCode"] if is_staff else auth.CUSTOMER_ROLE
                flash(f"Signed in as {account['FirstName']}.", "success")
                return redirect(auth.safe_next(request.args.get("next"), _home_for(role)))
    status = 401 if error else 200
    return render_template(template, staff=is_staff, email=email, error=error,
                           next=request.args.get("next", "")), status


@bp.route("/login", methods=["GET", "POST"])
def customer_login():
    return _login(auth.CUSTOMER)


@bp.route("/staff/login", methods=["GET", "POST"])
def staff_login():
    return _login(auth.EMPLOYEE)


@bp.post("/logout")
def logout():
    was_signed_in = g.user is not None
    auth.end_session()
    if was_signed_in:
        flash("You're signed out.", "info")
    return redirect(url_for("public.home"))
