"""Sign-in, sessions and role-based access (docs/04 sections 4 and 5.2).

Customers (D1 CUSTOMER) and employees (D5 EMPLOYEE) live in separate tables,
so they sign in on separate pages (decision D-5). The session stores only
the kind of account and its id; the account is re-read from the database on
every request, so a deactivated account loses access at once.
"""

import threading
import time
from collections import defaultdict, deque
from functools import wraps
from urllib.parse import urlsplit

from flask import abort, g, redirect, request, session, url_for
from werkzeug.security import check_password_hash

from app.db import query_one

CUSTOMER = "customer"
EMPLOYEE = "employee"
CUSTOMER_ROLE = "Customer"
STAFF_ROLES = ("Sales Staff", "Sales Manager")

# Login throttle (docs/04 section 5.2): 10 failed attempts per email in 15 minutes.
# Kept in memory, which is enough for the single gunicorn worker.
MAX_FAILURES = 10
WINDOW_SECONDS = 15 * 60
_failures = defaultdict(deque)
_failures_lock = threading.Lock()


# ---- Throttle ---------------------------------------------------------------

def _prune(attempts, now):
    while attempts and now - attempts[0] > WINDOW_SECONDS:
        attempts.popleft()


def is_throttled(email):
    with _failures_lock:
        attempts = _failures[email]
        _prune(attempts, time.monotonic())
        return len(attempts) >= MAX_FAILURES


def record_failure(email):
    with _failures_lock:
        attempts = _failures[email]
        now = time.monotonic()
        _prune(attempts, now)
        attempts.append(now)


def clear_failures(email):
    with _failures_lock:
        _failures.pop(email, None)


def reset_throttle():
    """For tests."""
    with _failures_lock:
        _failures.clear()


# ---- Checking credentials ----------------------------------------------------

def check_customer(email, password):
    """Returns (customer_row, None) or (None, reason) with reason in
    'failed' | 'inactive'. An unknown email and a wrong password give the
    same reason, so the form never reveals which emails are registered."""
    row = query_one(
        "SELECT CustomerID, FirstName, PasswordHash, IsActive FROM CUSTOMER WHERE EmailAddress = %s",
        (email,),
    )
    if not row or not check_password_hash(row["PasswordHash"], password):
        return None, "failed"
    if not row["IsActive"]:
        return None, "inactive"
    return row, None


def check_employee(email, password):
    row = query_one(
        "SELECT EmployeeID, FirstName, RoleCode, PasswordHash, IsActive FROM EMPLOYEE WHERE WorkEmail = %s",
        (email,),
    )
    if not row or not check_password_hash(row["PasswordHash"], password):
        return None, "failed"
    if not row["IsActive"]:
        return None, "inactive"
    return row, None


# ---- Session ----------------------------------------------------------------

def start_session(kind, account_id):
    """Sign in: a fresh session (no data carried over), kept for 8 hours."""
    session.clear()
    session.permanent = True
    session["user_type"] = kind
    session["user_id"] = account_id


def end_session():
    session.clear()


def load_current_user():
    """Runs before every request: g.user is the signed-in account, or None."""
    g.user = None
    g.nav_role = None
    kind, account_id = session.get("user_type"), session.get("user_id")
    if not kind or not account_id or request.endpoint == "static":
        return
    if kind == CUSTOMER:
        row = query_one(
            """SELECT CustomerID AS id, FirstName, LastName, EmailAddress AS email, IsActive
               FROM CUSTOMER WHERE CustomerID = %s""",
            (account_id,),
        )
        role = CUSTOMER_ROLE
    elif kind == EMPLOYEE:
        row = query_one(
            """SELECT EmployeeID AS id, FirstName, LastName, WorkEmail AS email, RoleCode, IsActive
               FROM EMPLOYEE WHERE EmployeeID = %s""",
            (account_id,),
        )
        role = row["RoleCode"] if row else None
    else:
        row, role = None, None
    if not row or not row["IsActive"]:
        session.clear()  # deleted or deactivated since signing in
        return
    g.user = {**row, "kind": kind, "role": role}
    g.nav_role = role


def safe_next(target, fallback):
    """Only follow ?next= to a path on this site (no open redirect)."""
    if target:
        parts = urlsplit(target)
        if not parts.scheme and not parts.netloc and target.startswith("/") and not target.startswith("//"):
            return target
    return fallback


# ---- Decorators ---------------------------------------------------------------

def customer_required(view):
    """Customers only. Anonymous visitors go to the customer login."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            return redirect(url_for("auth.customer_login", next=request.full_path.rstrip("?")))
        if g.user["kind"] != CUSTOMER:
            abort(403)
        return view(*args, **kwargs)
    return wrapped


def roles_required(*roles):
    """Employees with one of these RoleCodes. Anonymous visitors go to the
    staff login; customers and other roles get the 403 page."""
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if g.user is None:
                return redirect(url_for("auth.staff_login", next=request.full_path.rstrip("?")))
            if g.user["kind"] != EMPLOYEE or g.user["role"] not in roles:
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return decorator


staff_required = roles_required(*STAFF_ROLES)
manager_required = roles_required("Sales Manager")
admin_required = roles_required("Administrator")


def init_app(app):
    app.before_request(load_current_user)
