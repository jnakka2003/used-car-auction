"""Public pages: homepage and health check. Listings arrive in step 7."""

from flask import Blueprint, current_app, jsonify, render_template

from app.db import query_one
from app.services import listings

bp = Blueprint("public", __name__)


@bp.get("/")
def home():
    """Homepage: live featured auctions straight from the Auction File (3.3)."""
    return render_template(
        "public/home.html",
        featured=listings.featured_auctions(limit=6),
        upcoming=listings.upcoming_auctions(limit=3),
        summary=listings.live_summary(),
        second_chance_hours=listings.setting_value("SecondChanceHours", "48"),
    )


@bp.get("/healthz")
def health():
    """Railway health check (docs/04 section 13.2): the app and its database."""
    try:
        query_one("SELECT 1 AS ok")
    except Exception:
        current_app.logger.exception("HEALTH_CHECK database unreachable")
        return jsonify(status="error", database="unreachable"), 503
    return jsonify(status="ok", database="ok")
