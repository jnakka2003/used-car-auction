"""Sales manager screens (docs/04 section 4.3)."""

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from app.auth import manager_required
from app.services import vehicles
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
