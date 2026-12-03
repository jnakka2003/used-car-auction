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


# ---- 5.6 Vehicle form and 5.7 eligibility -------------------------------------

from datetime import datetime  # noqa: E402

from app.services.timeutil import today_et  # noqa: E402
from decimal import Decimal, InvalidOperation  # noqa: E402

CONDITIONS = ("Excellent", "Good", "Fair", "Poor")
_VIN = re.compile(r"^[A-HJ-NPR-Z0-9]{17}$")  # 17 letters and digits, no I, O or Q
_MONEY = re.compile(r"^\d+(\.\d{1,2})?$")

MESSAGES.update({
    "vin_format": "VIN must be 17 letters and digits, without I, O or Q.",
    "vin_taken": "A vehicle with this VIN is already in inventory.",
    "make_required": "Enter the make.",
    "model_required": "Enter the model.",
    "too_long": "{Label} must be {n} characters or fewer.",
    "year_range": "Model year must be between 1980 and {max_year}.",
    "mileage_range": "Mileage must be a whole number from 0 to 999,999.",
    "color_long": "Color must be 20 characters or fewer.",
    "condition_required": "Choose a condition grade.",
    "date_required": "Enter the date acquired.",
    "date_future": "Date acquired can't be in the future.",
    "asking_price": "Asking price must be $0.00 or more, with at most 2 decimals.",
    "guide_https": "Buyers Guide link must start with https://",
    "guide_required_eligible": "Buyers Guide link is required while the vehicle is approved for auction.",
    "photo_https": "Photo link must start with https://",
    "eligibility_needs_guide": "Add the Buyers Guide link to this vehicle before approving it for auction.",
    "eligibility_open_auction": "This vehicle has a scheduled or active auction. Cancel the auction before removing approval.",
    "reserve_price": "Reserve price must be $0.00 or more, with at most 2 decimals.",
    "reserve_locked": "The reserve can't change while this vehicle's auction is active.",
})


def parse_money(value):
    """'$12,500.5' -> Decimal('12500.50'); None when it isn't a money amount."""
    text = clean(value).replace("$", "").replace(",", "")
    if not _MONEY.match(text):
        return None
    try:
        return Decimal(text).quantize(Decimal("0.01"))
    except InvalidOperation:
        return None


def validate_money(value, error_key, minimum=Decimal("0"), allow_blank=False, maximum=Decimal("99999999.99")):
    if allow_blank and not clean(value):
        return None, None
    amount = parse_money(value)
    if amount is None or amount < minimum or amount > maximum:
        return clean(value), message(error_key)
    return amount, None


def validate_vin(value):
    vin = clean(value).upper()
    if not _VIN.match(vin):
        return vin, message("vin_format")
    return vin, None


def validate_text(value, required_key, label, max_len, required=True):
    text = clean(value)
    if not text:
        return (None, None) if not required else (text, message(required_key))
    if len(text) > max_len:
        return text, message("too_long", Label=label, n=max_len)
    return text, None


def validate_model_year(value, today=None):
    max_year = (today or today_et()).year + 1
    text = clean(value)
    if not text.isdigit() or not 1980 <= int(text) <= max_year:
        return text, message("year_range", max_year=max_year)
    return int(text), None


def validate_mileage(value):
    text = clean(value).replace(",", "")
    if not text.isdigit() or int(text) > 999999:
        return clean(value), message("mileage_range")
    return int(text), None


def validate_condition(value):
    value = clean(value)
    return (value, None) if value in CONDITIONS else (value, message("condition_required"))


def validate_date_acquired(value, today=None):
    text = clean(value)
    if not text:
        return text, message("date_required")
    try:
        day = datetime.strptime(text, "%Y-%m-%d").date()
    except ValueError:
        return text, message("date_required")
    if day > (today or today_et()):
        return text, message("date_future")
    return day, None


def validate_https_url(value, error_key, allow_local_photo=False):
    url = clean(value)
    if not url:
        return None, None
    if allow_local_photo and re.fullmatch(r"/static/img/vehicles/[A-Za-z0-9_.-]+\.(jpg|jpeg|png|webp)", url):
        return url, None  # a licensed photo stored in the app (Q-11)
    if not url.lower().startswith("https://") or len(url) > 255 or " " in url:
        return url, message(error_key)
    return url, None
