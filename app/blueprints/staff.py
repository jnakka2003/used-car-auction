"""Sales staff screens (docs/04 section 4.2). Sales Managers can use them too."""

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from app.auth import staff_required
from app.services import bidding, closing, customers, listings, notifications, vehicles
from app.services.timeutil import format_et, utc_to_et_input

bp = Blueprint("staff", __name__, url_prefix="/staff")

VEHICLE_LABELS = {
    "VIN": "VIN", "Make": "Make", "Model": "Model", "ModelYear": "Model year", "Mileage": "Mileage",
    "ExteriorColor": "Exterior color", "ConditionGrade": "Condition grade", "DateAcquired": "Date acquired",
    "AskingPrice": "Asking price", "BuyersGuideURL": "Buyers Guide link", "PhotoURL": "Photo link",
}


def vehicle_name(row):
    return f"{row['ModelYear']} {row['Make']} {row['Model']}"


# ---- Dashboard --------------------------------------------------------------------------

@bp.get("")
@staff_required
def dashboard():
    closing.activate_due()
    return render_template("staff/dashboard.html", d=listings.dashboard(),
                           is_manager=g.user["role"] == "Sales Manager")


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


# ---- 3.0 Manage Auction Listings (UR-7) -------------------------------------------

LISTING_LABELS = {"VehicleID": "Vehicle", "StartingPrice": "Starting price", "MinBidIncrement": "Minimum bid increment",
                  "OpenDateTime": "Bidding opens", "CloseDateTime": "Bidding closes"}


@bp.get("/auctions")
@staff_required
def auction_list():
    status = request.args.get("status", "all")
    if status not in listings.STAFF_FILTERS:
        status = "all"
    return render_template("staff/auction_list.html", rows=listings.staff_auctions(status), status=status,
                           statuses=listings.STAFF_FILTERS)


def _confirmation(auction_id, status, clean):
    vehicle = vehicles.get_vehicle(clean["VehicleID"])
    return (f"Auction #{auction_id} saved for {vehicle_name(vehicle)}. Status: {status}. "
            f"Opens {format_et(clean['OpenDateTime'])}; closes {format_et(clean['CloseDateTime'])}.")


def _listing_form(auction=None):
    if request.method == "POST":
        form = {k: request.form.get(k, "") for k in LISTING_LABELS}
        clean, errors = listings.validate_listing(form)
        if not errors:
            if auction:
                status, error = listings.update_listing(auction["AuctionID"], clean)
                auction_id = auction["AuctionID"]
            else:
                auction_id, status, error = listings.create_listing(clean, g.user["id"])
            if error:
                errors["VehicleID" if "vehicle" in error.lower() else "OpenDateTime"] = error
            else:
                flash(_confirmation(auction_id, status, clean), "success")
                return redirect(url_for("staff.auction_list"))
    else:
        errors = {}
        if auction:
            form = {"VehicleID": auction["VehicleID"], "StartingPrice": f"{auction['StartingPrice']:.2f}",
                    "MinBidIncrement": f"{auction['MinBidIncrement']:.2f}",
                    "OpenDateTime": utc_to_et_input(auction["OpenDateTime"]),
                    "CloseDateTime": utc_to_et_input(auction["CloseDateTime"])}
        else:
            form = {"VehicleID": request.args.get("vehicle", ""), "MinBidIncrement": f"{listings.default_increment():.2f}"}
    options = [(r["VehicleID"], f"{r['ModelYear']} {r['Make']} {r['Model']} (VIN …{r['VIN'][-6:]})")
               for r in listings.listable_vehicles(auction["VehicleID"] if auction else None)]
    return render_template("staff/auction_form.html", form=form, errors=errors, auction=auction,
                           options=options, default_increment=listings.default_increment()), (400 if errors else 200)


@bp.route("/auctions/new", methods=["GET", "POST"])
@staff_required
def auction_new():
    return _listing_form()


@bp.route("/auctions/<int:auction_id>/edit", methods=["GET", "POST"])
@staff_required
def auction_edit(auction_id):
    auction = listings.get_auction(auction_id)
    if not auction:
        abort(404)
    if auction["Status"] != "Scheduled":
        flash(listings.MESSAGES["edit_scheduled_only"], "error")
        return redirect(url_for("staff.auction_list"))
    return _listing_form(auction)


@bp.route("/auctions/<int:auction_id>/cancel", methods=["GET", "POST"])
@staff_required
def auction_cancel(auction_id):
    """Cancel asks first on its own page (works without JavaScript)."""
    auction = listings.get_auction(auction_id)
    if not auction:
        abort(404)
    if request.method == "POST":
        error = listings.cancel_listing(auction_id)
        if error:
            flash(error, "error")
        else:
            flash(f"Auction #{auction_id} cancelled.", "success")
        return redirect(url_for("staff.auction_list"))
    return render_template("staff/auction_cancel.html", a=auction)


# ---- 4.0 Walk-in bids (UR-8, docs/04 5.5) -----------------------------------------------

WALK_IN_CONFIRM = "Confirm that the customer asked for this bid."


@bp.get("/customers")
@staff_required
def customer_lookup():
    """Find a registered customer by email or phone (D1 read for 4.1)."""
    q = request.args.get("q", "").strip()
    matches = customers.find_customers(q) if q else []
    error = customers.NO_MATCH if q and not matches else None
    live = listings.featured_auctions(limit=50) if matches else []
    return render_template("staff/customer_lookup.html", q=q, matches=matches, error=error, live=live)


@bp.route("/auctions/<int:auction_id>/walk-in-bid", methods=["GET", "POST"])
@staff_required
def walk_in_bid(auction_id):
    """Walk-In Bid -> Bid Status (4.1 to 4.4): step 1 finds the customer, steps
    2 to 4 show them, take the amount and the staff member's confirmation."""
    from app.blueprints.public import parse_bid_amount

    closing.sync_auction(auction_id)
    auction = listings.get_auction(auction_id)
    if not auction:
        abort(404)
    q = request.values.get("q", "").strip()
    customer, lookup_error, errors, amount_text, confirmed = None, None, {}, "", False

    customer_id = request.values.get("customer", "")
    if customer_id.isdigit():
        customer = customers.get_customer(int(customer_id))
    elif q:
        matches = customers.find_customers(q)
        if len(matches) == 1:
            customer = matches[0]
        else:
            lookup_error = customers.NO_MATCH

    status = 200
    if request.method == "POST" and customer:
        amount_text = request.form.get("BidAmount", "")
        confirmed = bool(request.form.get("Confirm"))
        amount, error = parse_bid_amount(amount_text)
        if error:
            errors["BidAmount"] = error
        if not confirmed:
            errors["Confirm"] = WALK_IN_CONFIRM
        if not errors:
            # R1 (this customer), R2 (the signed-in employee), then R3 to R5 under the lock.
            result = bidding.place_bid(auction_id, customer["CustomerID"], amount, source="Walk-In",
                                       employee_id=g.user["id"])
            if result.get("closed"):
                closing.after_close([result["closed"]])
            if result.accepted:
                if result["previous_leader"]:
                    notifications.outbid(result["previous_leader"], auction_id)  # 4.4, after the commit
                flash(f"Walk-in bid of ${amount:,.2f} accepted for {customer['FirstName']} {customer['LastName']}. "
                      f"Entered by {g.user['FirstName']} {g.user['LastName']}.", "success")
                return redirect(url_for("staff.bid_history", auction_id=auction_id))
            errors["BidAmount"] = result["message"]
            auction = listings.get_auction(auction_id)
        status = 400
    elif request.method == "POST":
        lookup_error = lookup_error or customers.NO_MATCH
        status = 400
    if customer and not amount_text and auction["Status"] == "Active":
        amount_text = f"{auction['MinNextBid']:.2f}"
    return render_template("staff/walk_in_bid.html", a=auction, q=q, customer=customer,
                           lookup_error=lookup_error, errors=errors, amount_text=amount_text,
                           confirmed=confirmed), status


# ---- 4.5 Bid History (UR-9) and 5.3 Closing Summary (UR-10) ------------------------------

@bp.get("/auctions/<int:auction_id>/bids")
@staff_required
def bid_history(auction_id):
    closing.sync_auction(auction_id)
    auction = listings.get_auction(auction_id)
    if not auction:
        abort(404)
    return render_template("staff/bid_history.html", a=auction, bids=bidding.bid_history(auction_id))


@bp.get("/auctions/<int:auction_id>/summary")
@staff_required
def closing_summary(auction_id):
    closing.sync_auction(auction_id)
    summary = closing.closing_summary(auction_id)
    if not summary:
        abort(404)
    return render_template("staff/closing_summary.html", s=summary, a=summary["a"],
                           is_manager=g.user["role"] == "Sales Manager")
