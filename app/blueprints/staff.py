"""Sales staff screens (docs/04 section 4.2). Sales Managers can use them too."""

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from app.auth import staff_required
from app.services import vehicles

bp = Blueprint("staff", __name__, url_prefix="/staff")

VEHICLE_LABELS = {
    "VIN": "VIN", "Make": "Make", "Model": "Model", "ModelYear": "Model year", "Mileage": "Mileage",
    "ExteriorColor": "Exterior color", "ConditionGrade": "Condition grade", "DateAcquired": "Date acquired",
    "AskingPrice": "Asking price", "BuyersGuideURL": "Buyers Guide link", "PhotoURL": "Photo link",
}


def vehicle_name(row):
    return f"{row['ModelYear']} {row['Make']} {row['Model']}"


# ---- 2.0 Maintain Vehicle Inventory -----------------------------------------------

@bp.get("/vehicles")
@staff_required
def vehicle_list():
    show = request.args.get("show", "all")
    if show not in vehicles.FILTERS:
        show = "all"
    return render_template("staff/vehicle_list.html", rows=vehicles.list_vehicles(show), show=show,
                           is_manager=g.user["role"] == "Sales Manager")


def _vehicle_form(existing=None):
    form, errors = dict(existing or {}), {}
    if request.method == "POST":
        form = {k: request.form.get(k, "") for k in VEHICLE_LABELS}
        clean, errors = vehicles.validate(form, existing)
        if not errors:
            try:
                if existing:
                    vehicles.update_vehicle(existing["VehicleID"], clean)
                else:
                    vehicles.create_vehicle(clean)
            except vehicles.DuplicateVin:
                errors["VIN"] = vehicles.v.message("vin_taken")
            else:
                flash(f"Vehicle {vehicle_name(clean)} (VIN …{clean['VIN'][-6:]}) saved.", "success")
                return redirect(url_for("staff.vehicle_list"))
    return render_template("staff/vehicle_form.html", form=form, errors=errors, existing=existing,
                           labels=VEHICLE_LABELS), (400 if errors else 200)


@bp.route("/vehicles/new", methods=["GET", "POST"])
@staff_required
def vehicle_new():
    return _vehicle_form()


@bp.route("/vehicles/<int:vehicle_id>/edit", methods=["GET", "POST"])
@staff_required
def vehicle_edit(vehicle_id):
    existing = vehicles.get_vehicle(vehicle_id)
    if not existing:
        abort(404)
    return _vehicle_form(existing)
