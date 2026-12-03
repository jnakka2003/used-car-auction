"""Administrator screens (docs/04 section 4.4): staff accounts, system settings
and the manual close button."""

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from app.auth import admin_required
from app.services import admin, closing

bp = Blueprint("admin", __name__, url_prefix="/admin")

EMPLOYEE_LABELS = {"FirstName": "First name", "LastName": "Last name", "WorkEmail": "Work email",
                   "WorkPhone": "Work phone", "RoleCode": "Role", "Password": "Password", "IsActive": "Active"}


@bp.get("/employees")
@admin_required
def employee_list():
    return render_template("admin/employee_list.html", rows=admin.list_employees())


def _employee_form(existing=None):
    errors = {}
    form = dict(existing or {"IsActive": True})
    if request.method == "POST":
        form = {k: request.form.get(k, "") for k in EMPLOYEE_LABELS}
        clean, errors = admin.validate_employee(form, is_new=existing is None)
        form["IsActive"] = clean["IsActive"]
        if not errors:
            employee_id, errors = admin.save_employee(clean, existing["EmployeeID"] if existing else None, g.user["id"])
            if not errors:
                flash(f"Employee #{employee_id} saved as {clean['RoleCode']}.", "success")
                return redirect(url_for("admin.employee_list"))
    form.pop("Password", None)
    return render_template("admin/employee_form.html", form=form, errors=errors, existing=existing,
                           roles=admin.ROLES, is_self=existing and existing["EmployeeID"] == g.user["id"]), \
        (400 if errors else 200)


@bp.route("/employees/new", methods=["GET", "POST"])
@admin_required
def employee_new():
    return _employee_form()


@bp.route("/employees/<int:employee_id>/edit", methods=["GET", "POST"])
@admin_required
def employee_edit(employee_id):
    existing = admin.get_employee(employee_id)
    if not existing:
        abort(404)
    return _employee_form(existing)


@bp.get("/settings")
@admin_required
def settings(errors=None, values=None, status=200):
    return render_template("admin/settings.html", rows=admin.list_settings(), errors=errors or {},
                           values=values or {}), status


@bp.post("/settings/<name>")
@admin_required
def setting_update(name):
    if name not in ("DefaultBidIncrement", "SecondChanceHours"):
        abort(404)
    value, description, errors = admin.validate_setting(
        name, request.form.get("SettingValue"), request.form.get("SettingDescription"))
    if errors:
        return settings(errors={name: errors},
                        values={name: {"SettingValue": request.form.get("SettingValue", ""),
                                       "SettingDescription": request.form.get("SettingDescription", "")}},
                        status=400)
    admin.update_setting(name, value, description, g.user["id"])
    flash(f"Setting {name} changed to {value}.", "success")
    return redirect(url_for("admin.settings"))


@bp.post("/close-job")
@admin_required
def run_close_job():
    """"Close expired auctions now": the same safe job as the scheduler. It only
    closes auctions whose close time has passed."""
    outcomes = closing.run_close_job()
    if outcomes:
        flash(f"{len(outcomes)} expired {'auction' if len(outcomes) == 1 else 'auctions'} closed: "
              + ", ".join(f"#{o['AuctionID']} {o['result']}" for o in outcomes) + ".", "success")
    else:
        flash("No auction was waiting to close. Every expired auction is already closed.", "info")
    return redirect(url_for("admin.settings"))
