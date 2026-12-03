"""Jinja filters, navigation and error pages shared by every screen."""

import json
from functools import lru_cache
from pathlib import Path

from decimal import Decimal, InvalidOperation

from flask import current_app, g, render_template, request

from app.services.timeutil import format_date, format_et

# Navigation per role (docs/04 section 4). An item only appears once its
# route exists, so the menu grows as the build steps add screens.
NAV_ITEMS = {
    None: [("Auctions", "public.auction_list"), ("Help", "public.help")],
    "Customer": [
        ("Auctions", "public.auction_list"),
        ("My bids", "account.my_bids"),
        ("Help", "public.help"),
    ],
    "Sales Staff": [
        ("Dashboard", "staff.dashboard"),
        ("Vehicles", "staff.vehicle_list"),
        ("Auctions", "staff.auction_list"),
        ("Help", "public.help"),
    ],
    "Sales Manager": [
        ("Dashboard", "staff.dashboard"),
        ("Vehicles", "staff.vehicle_list"),
        ("Auctions", "staff.auction_list"),
        ("Reports", "manager.report_menu"),
        ("Help", "public.help"),
    ],
    "Administrator": [
        ("Employees", "admin.employee_list"),
        ("Settings", "admin.settings"),
        ("Help", "public.help"),
    ],
}


VEHICLE_PHOTOS = "/static/img/vehicles/"
_CREDITS_FILE = Path(__file__).resolve().parent / "static" / "img" / "vehicles" / "credits.json"


@lru_cache(maxsize=1)
def photo_credits():
    """Credits for the Wikimedia Commons photos (Q-11): file name -> author, license, source."""
    try:
        return json.loads(_CREDITS_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def photo_credit(url):
    """The credit for a vehicle photo stored in the app, or None."""
    if url and url.startswith(VEHICLE_PHOTOS):
        return photo_credits().get(url[len(VEHICLE_PHOTOS):])
    return None


def money(value, blank="—"):
    """12500 -> '$12,500.00'. None -> an em dash."""
    if value is None or value == "":
        return blank
    try:
        amount = Decimal(str(value))
    except InvalidOperation:
        return blank
    sign = "-" if amount < 0 else ""
    return f"{sign}${abs(amount):,.2f}"


def number(value, blank="—"):
    """48200 -> '48,200'."""
    if value is None:
        return blank
    return f"{int(value):,}"


def time_left(seconds):
    """Seconds until a deadline -> '2d 4h', '3h 12m', '42m 10s', or 'Bidding closed'.

    Must match timeLeft() in static/js/home.js, which keeps it ticking.
    """
    if seconds is None:
        return ""
    seconds = int(seconds)
    if seconds <= 0:
        return "Bidding closed"
    days, rest = divmod(seconds, 86400)
    hours, rest = divmod(rest, 3600)
    minutes, secs = divmod(rest, 60)
    if days:
        return f"{days}d {hours}h"
    if hours:
        return f"{hours}h {minutes}m"
    return f"{minutes}m {secs:02d}s"


def has_endpoint(endpoint):
    """True once a build step has added this route (links appear only then)."""
    return endpoint in current_app.view_functions


def nav_items():
    """(label, endpoint, is_current) for the current user's role."""
    role = getattr(g, "nav_role", None)
    items = []
    for label, endpoint in NAV_ITEMS.get(role, NAV_ITEMS[None]):
        if endpoint in current_app.view_functions:
            items.append((label, endpoint, request.endpoint == endpoint))
    return items


def _error_page(template, status):
    def handler(error):
        if status == 500:
            current_app.logger.exception("SERVER_ERROR %s %s", request.method, request.path)
        return render_template(template), status
    return handler


def init_app(app):
    app.jinja_env.filters["money"] = money
    app.jinja_env.filters["number"] = number
    app.jinja_env.filters["et"] = format_et
    app.jinja_env.filters["date"] = format_date
    app.jinja_env.filters["time_left"] = time_left
    app.jinja_env.trim_blocks = True
    app.jinja_env.lstrip_blocks = True

    @app.context_processor
    def inject_layout():
        return {"nav_items": nav_items, "has_endpoint": has_endpoint, "photo_credit": photo_credit,
                "site_name": "Used Car Auction"}

    app.register_error_handler(403, _error_page("errors/403.html", 403))
    app.register_error_handler(404, _error_page("errors/404.html", 404))
    app.register_error_handler(500, _error_page("errors/500.html", 500))
