"""Public pages: homepage and health check. Listings arrive in step 7."""

import re
from decimal import Decimal

from flask import (Blueprint, abort, current_app, flash, g, jsonify, redirect, render_template,
                   request, session, url_for)

from app.db import query_one
from app.auth import customer_required
from app.services import bidding, closing, listings, notifications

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
    closing.activate_due()  # activate-on-load for the list (docs/04 7.2 step a)
    filters, errors = listings.parse_filters(request.args)
    rows, total = listings.search(filters)
    pages = max(1, -(-total // listings.PAGE_SIZE))
    return render_template("public/auction_list.html", rows=rows, total=total, filters=filters,
                           errors=errors, makes=listings.live_makes(), sorts=listings.SORTS,
                           pages=pages, upcoming=listings.upcoming_auctions(limit=6),
                           has_filters=any(request.args.get(k) for k in
                                           ("make", "model", "year_from", "year_to", "price_min", "price_max", "mileage_max")))


def _render_detail(auction_id, bid_error=None, bid_value=None, status=200):
    closing.sync_auction(auction_id)  # sync-on-load: activate or close it first (docs/04 7.2)
    auction = listings.get_auction(auction_id)
    if not auction:
        abort(404)
    viewer = None
    if g.user and g.user["kind"] == "customer":
        viewer = bidding.standing(auction_id, g.user["id"])
    flash_price = session.pop("price_flash", None) == auction_id
    return render_template("public/auction_detail.html", a=auction, viewer=viewer, bid_error=bid_error,
                           bid_value=bid_value, flash_price=flash_price), status


@bp.get("/auctions/<int:auction_id>")
def auction_detail(auction_id):
    """3.4 Display Listing Details (UR-3) with the bid panel (UR-4, UR-5)."""
    return _render_detail(auction_id)


_AMOUNT = re.compile(r"^\d+(\.\d{1,2})?$")


def parse_bid_amount(text):
    """The bid form's money check (docs/04 5.4), before any rule runs.
    Returns (Decimal, None) or (None, message)."""
    cleaned = (text or "").strip().replace("$", "").replace(",", "")
    if not cleaned:
        return None, "Enter a bid amount."
    if not _AMOUNT.match(cleaned):
        if re.match(r"^-?\d*\.?\d+$", cleaned) and Decimal(cleaned) <= 0:
            return None, "Enter an amount greater than $0."
        return None, "Use dollars and cents only, like 12500 or 12500.00."
    amount = Decimal(cleaned)
    if amount <= 0:
        return None, "Enter an amount greater than $0."
    return amount, None


@bp.post("/auctions/<int:auction_id>/bid")
@customer_required
def place_bid(auction_id):
    """Online Bid -> Bid Status (4.1 to 4.3, UR-4)."""
    raw = request.form.get("BidAmount", "")
    amount, error = parse_bid_amount(raw)
    if error:
        return _render_detail(auction_id, bid_error=error, bid_value=raw, status=400)
    result = bidding.place_bid(auction_id, g.user["id"], amount, source="Online")
    if result.get("closed"):
        closing.after_close([result["closed"]])  # the bid found it expired and closed it (R4)
    if not result.accepted:
        # R5's message already names the minimum next bid (docs/02 1.3.2).
        return _render_detail(auction_id, bid_error=result["message"], bid_value=raw, status=409)
    if result["previous_leader"]:
        notifications.outbid(result["previous_leader"], auction_id)  # 4.4, after the commit
    session["price_flash"] = auction_id  # 7.5: the new price flashes once
    flash(result["message"], "success")
    return redirect(url_for("public.auction_detail", auction_id=auction_id))


@bp.get("/photo-credits")
def photo_credits():
    """Who took each vehicle photo, under which license (Q-11)."""
    from app.templating import photo_credits as credits
    return render_template("public/photo_credits.html", credits=credits())


@bp.get("/favicon.ico")
def favicon():
    """Browsers ask for /favicon.ico whatever the page says; send the SVG icon."""
    return redirect(url_for("static", filename="img/favicon.svg"), code=301)


@bp.get("/healthz")
def health():
    """Railway health check (docs/04 section 13.2): the app and its database."""
    try:
        query_one("SELECT 1 AS ok")
    except Exception:
        current_app.logger.exception("HEALTH_CHECK database unreachable")
        return jsonify(status="error", database="unreachable"), 503
    from app import scheduler

    return jsonify(status="ok", database="ok", close_job=scheduler.state)


# ---- Online help and bidder terms (docs/04 section 4.1) -----------------------------------

def _help_context():
    return {"hours": listings.setting_value("SecondChanceHours", "48"),
            "phone": current_app.config.get("DEALERSHIP_PHONE") or ""}


@bp.get("/help")
def help():
    return render_template("help/index.html", **_help_context())


@bp.get("/help/bidding")
def help_bidding():
    return render_template("help/bidding.html", **_help_context())


@bp.get("/help/staff")
def help_staff():
    return render_template("help/staff.html", **_help_context())


@bp.get("/terms")
def terms():
    return render_template("help/terms.html", **_help_context())
