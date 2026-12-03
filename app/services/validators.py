"""Field validators and the user-facing message catalog (docs/04 section 5).

Every validator takes the raw form value and returns (clean_value, error).
error is None when the value is valid. Messages are written once here so
forms, tests and the Milestone 3 report all quote the same words.
"""

import re

NAME_MAX = 50
EMAIL_MAX = 254
PASSWORD_MIN = 10

# Letters (including accented ones), spaces, hyphens and apostrophes.
_NAME = re.compile(r"^[A-Za-zÀ-ÖØ-öø-ÿ][A-Za-zÀ-ÖØ-öø-ÿ '’-]*$")
_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s.]+$")
_PHONE_FORMATTING = re.compile(r"[\s().\-+]")

MESSAGES = {
    # 5.1 Registration
    "name_required": "Enter your {label}.",
    "name_chars": "{Label} can use letters, spaces, hyphens and apostrophes only.",
    "name_long": "{Label} must be 50 characters or fewer.",
    "email_required": "Enter your email address.",
    "email_format": "Enter an email address like name@example.com.",
    "email_taken": "An account with this email already exists. Log in instead.",
    "phone_required": "Enter your phone number.",
    "phone_format": "Phone number must be 10 to 15 digits.",
    "password_short": "Password must be at least 10 characters.",
    "password_mismatch": "Passwords don't match.",
    "terms_required": "You must accept the bidder terms to register.",
    # 5.2 Login
    "login_failed": "Email or password is incorrect.",
    "login_required_fields": "Enter your email and password.",
    "customer_inactive": "Your account can’t sign in right now. Please contact the dealership.",
    "employee_inactive": "This account is inactive. Contact the administrator.",
    "login_throttled": "Too many sign-in attempts for this email. Wait 15 minutes and try again.",
    # Shared
    "form_expired": "This form expired before it was sent. Please try again.",
}


def message(key, **values):
    return MESSAGES[key].format(**values)


def clean(value):
    return (value or "").strip()


def validate_name(value, label):
    """First or last name. label is e.g. 'first name'."""
    value = clean(value)
    fmt = {"label": label, "Label": label[0].upper() + label[1:]}
    if not value:
        return value, message("name_required", **fmt)
    if len(value) > NAME_MAX:
        return value, message("name_long", **fmt)
    if not _NAME.match(value):
        return value, message("name_chars", **fmt)
    return value, None


def validate_email(value):
    """Lower-cased and trimmed; name@domain.tld; at most 254 characters."""
    value = clean(value).lower()
    if not value:
        return value, message("email_required")
    if len(value) > EMAIL_MAX or not _EMAIL.match(value):
        return value, message("email_format")
    return value, None


def validate_phone(value):
    """Spaces, dashes, dots, parentheses and + are removed; 10 to 15 digits remain."""
    raw = clean(value)
    if not raw:
        return raw, message("phone_required")
    digits = _PHONE_FORMATTING.sub("", raw)
    if not digits.isdigit() or not 10 <= len(digits) <= 15:
        return raw, message("phone_format")
    return digits, None


def validate_new_password(password, confirm):
    """Returns (password, password_error, confirm_error)."""
    password = password or ""
    if len(password) < PASSWORD_MIN:
        return password, message("password_short"), None
    if password != (confirm or ""):
        return password, None, message("password_mismatch")
    return password, None, None
