"""Public pages: homepage and health check. Listings arrive in step 7."""

from flask import Blueprint, abort, current_app, jsonify, render_template, request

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


@bp.get("/auctions")
def auction_list():
    """3.3 Search Auction Listings (UR-2): live auctions matching the filters."""
    filters, errors = listings.parse_filters(request.args)
    rows, total = listings.search(filters)
    pages = max(1, -(-total // listings.PAGE_SIZE))
    return render_template("public/auction_list.html", rows=rows, total=total, filters=filters,
                           errors=errors, makes=listings.live_makes(), sorts=listings.SORTS,
                           pages=pages, upcoming=listings.upcoming_auctions(limit=6),
                           has_filters=any(request.args.get(k) for k in
                                           ("make", "model", "year_from", "year_to", "price_min", "price_max", "mileage_max")))


@bp.get("/auctions/<int:auction_id>")
def auction_detail(auction_id):
    """3.4 Display Listing Details (UR-3)."""
    auction = listings.get_auction(auction_id)
    if not auction:
        abort(404)
    return render_template("public/auction_detail.html", a=auction)


@bp.get("/photo-credits")
def photo_credits():
    """Who took each vehicle photo, under which license (Q-11)."""
    from app.templating import photo_credits as credits
    return render_template("public/photo_credits.html", credits=credits())


@bp.get("/healthz")
def health():
    """Railway health check (docs/04 section 13.2): the app and its database."""
    try:
        query_one("SELECT 1 AS ok")
    except Exception:
        current_app.logger.exception("HEALTH_CHECK database unreachable")
        return jsonify(status="error", database="unreachable"), 503
    return jsonify(status="ok", database="ok")
