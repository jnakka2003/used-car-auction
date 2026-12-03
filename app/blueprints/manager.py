"""Sales manager screens (docs/04 section 4.3)."""

from flask import Blueprint, abort, current_app, flash, g, redirect, render_template, request, url_for

from app.auth import manager_required
from app.services import closing, notifications, vehicles
from app.templating import money

bp = Blueprint("manager", __name__, url_prefix="/manager")


# ---- 2.0 Eligibility Approval (UR-11) ------------------------------------------------

@bp.route("/vehicles/<int:vehicle_id>/eligibility", methods=["GET", "POST"])
@manager_required
def eligibility(vehicle_id):
    vehicle = vehicles.get_vehicle(vehicle_id)
    if not vehicle:
        abort(404)
    errors = {}
    eligible = bool(vehicle["IsAuctionEligible"])
    reserve_text = "" if vehicle["ReservePrice"] is None else f"{vehicle['ReservePrice']:.2f}"
    if request.method == "POST":
        eligible = bool(request.form.get("IsAuctionEligible"))
        reserve_text = request.form.get("ReservePrice", "")
        errors = vehicles.set_eligibility(vehicle_id, eligible, reserve_text, g.user["id"])
        if not errors:
            saved = vehicles.get_vehicle(vehicle_id)
            name = f"{saved['ModelYear']} {saved['Make']} {saved['Model']}"
            if saved["IsAuctionEligible"]:
                reserve = money(saved["ReservePrice"]) if saved["ReservePrice"] is not None else "none"
                flash(f"{name} approved for auction. Reserve: {reserve}.", "success")
            else:
                flash(f"{name} is no longer approved for auction.", "info")
            return redirect(url_for("staff.vehicle_list"))
    return render_template("manager/eligibility_form.html", vehicle=vehicle, eligible=eligible,
                           reserve_text=reserve_text, errors=errors), (400 if errors else 200)


# ---- 5.4 Offer Second Chance (UR-13, docs/04 5.9) ------------------------------------------

@bp.get("/auctions/<int:auction_id>/second-chance")
@manager_required
def second_chance_review(auction_id):
    summary = closing.closing_summary(auction_id)
    if not summary:
        abort(404)
    return render_template("manager/second_chance.html", s=summary, a=summary["a"],
                           bidders=closing.ranked_bidders(auction_id))


@bp.post("/auctions/<int:auction_id>/second-chance")
@manager_required
def second_chance_offer(auction_id):
    """Second Chance Decision = offer to the next bidder."""
    bid_id = request.form.get("BidID", "")
    outcome, error = closing.second_chance(auction_id, int(bid_id) if bid_id.isdigit() else 0)
    if error:
        flash(error, "error")
    else:
        try:  # 5.3 after the commit: Winning Notice (second chance wording) and a new Closing Summary
            notifications.auction_closed(outcome, second_chance=True)
        except Exception:
            current_app.logger.exception("EMAIL_FAILED auction=%s", auction_id)
        c = outcome["customer"]
        if c:
            flash(f"Second chance offer sent to {c['FirstName']} {c['LastName']} at {money(c['BidAmount'])}. "
                  f"They have {_hours()} hours to confirm with sales staff.", "success")
        else:
            flash(f"No eligible bidder is left. Auction #{auction_id} is now No Qualifying Bid, "
                  "and the vehicle can be listed again.", "info")
    return redirect(url_for("manager.second_chance_review", auction_id=auction_id))


@bp.post("/auctions/<int:auction_id>/confirm-sale")
@manager_required
def confirm_sale(auction_id):
    """Second Chance Decision = confirm sale (Second Chance -> Won)."""
    bid_id = request.form.get("BidID", "")
    bid, error = closing.confirm_sale(auction_id, int(bid_id) if bid_id.isdigit() else 0)
    if error:
        flash(error, "error")
    else:
        flash(f"Sale confirmed. {bid['FirstName']} {bid['LastName']}'s bid is now Won.", "success")
    return redirect(url_for("manager.second_chance_review", auction_id=auction_id))


def _hours():
    from app.services.listings import setting_value
    return setting_value("SecondChanceHours", "48")


# ---- 6.0 Generate Management Reports (UR-12, docs/04 section 6) ---------------------------------

def _generated():
    from app.services.timeutil import format_et
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    return f"Generated {format_et(now)} by {g.user['FirstName']} {g.user['LastName']}"


@bp.get("/reports")
@manager_required
def report_menu():
    from app.services import reports
    start, end, errors = reports.parse_range(request.args)
    return render_template("manager/reports/index.html", start=start, end=end, errors=errors)


@bp.get("/reports/active")
@manager_required
def report_active():
    from app.services import closing as closing_service, reports
    closing_service.activate_due()
    return render_template("manager/reports/active.html", rows=reports.active_auctions(), generated=_generated())


@bp.get("/reports/completed")
@manager_required
def report_completed():
    from app.services import reports
    start, end, errors = reports.parse_range(request.args)
    rows, totals = reports.completed_auctions(start, end)
    return render_template("manager/reports/completed.html", rows=rows, totals=totals, start=start, end=end,
                           errors=errors, label=reports.range_label(start, end), generated=_generated())


@bp.get("/reports/performance")
@manager_required
def report_performance():
    from app.services import reports
    start, end, errors = reports.parse_range(request.args)
    overall, months = reports.performance(start, end)
    return render_template("manager/reports/performance.html", overall=overall, months=months, start=start, end=end,
                           errors=errors, label=reports.range_label(start, end), generated=_generated())


@bp.get("/reports/aging")
@manager_required
def report_aging():
    from app.services import reports
    min_days, eligible_only, errors = reports.parse_aging(request.args)
    return render_template("manager/reports/aging.html", rows=reports.aging_inventory(min_days, eligible_only),
                           min_days=request.args.get("min_days", min_days) if errors else min_days,
                           eligible_only=eligible_only, errors=errors, highlight=reports.AGING_HIGHLIGHT,
                           generated=_generated())
