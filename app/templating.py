"""Jinja filters, navigation and error pages shared by every screen."""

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
    app.jinja_env.trim_blocks = True
    app.jinja_env.lstrip_blocks = True

    @app.context_processor
    def inject_layout():
        return {"nav_items": nav_items, "site_name": "Used Car Auction"}

    app.register_error_handler(403, _error_page("errors/403.html", 403))
    app.register_error_handler(404, _error_page("errors/404.html", 404))
    app.register_error_handler(500, _error_page("errors/500.html", 500))
