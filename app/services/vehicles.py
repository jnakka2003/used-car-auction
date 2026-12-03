"""Process 2.0 Maintain Vehicle Inventory (docs/02 section 1.2, UR-11).

Sales staff enter Vehicle Data; the sales manager gives the Eligibility
Approval (IsAuctionEligible, ReservePrice, ApprovedByEmployeeID). Days on lot
is never stored: it is calculated from DateAcquired (docs/02 section 2.5).
"""

import pymysql

from app.db import execute, query_all, query_one, transaction
from app.services import validators as v
from app.services.timeutil import today_et

FIELDS = ("VIN", "Make", "Model", "ModelYear", "Mileage", "ExteriorColor", "ConditionGrade",
          "DateAcquired", "AskingPrice", "BuyersGuideURL", "PhotoURL")

FILTERS = {
    "all": "",
    "eligible": "AND v.IsAuctionEligible = 1",
    "not-eligible": "AND v.IsAuctionEligible = 0",
    "listed": "AND open_a.AuctionStatus IS NOT NULL",
}

_OPEN_AUCTION = """
    LEFT JOIN AUCTION open_a ON open_a.AuctionID = (
        SELECT a.AuctionID FROM AUCTION a
        WHERE a.VehicleID = v.VehicleID AND a.AuctionStatus IN ('Scheduled', 'Active')
        ORDER BY a.AuctionID DESC LIMIT 1)
"""


def list_vehicles(show="all"):
    """Inventory with days on lot and any Scheduled or Active auction."""
    where = FILTERS.get(show, "")
    return query_all(
        f"""SELECT v.*, DATEDIFF(%s, v.DateAcquired) AS DaysOnLot,
                   open_a.AuctionID AS OpenAuctionID, open_a.AuctionStatus AS OpenAuctionStatus
            FROM VEHICLE v {_OPEN_AUCTION}
            WHERE 1 = 1 {where}
            ORDER BY DaysOnLot DESC, v.VehicleID""",
        (today_et(),),
    )


def get_vehicle(vehicle_id):
    return query_one(
        f"""SELECT v.*, DATEDIFF(%s, v.DateAcquired) AS DaysOnLot,
                   open_a.AuctionID AS OpenAuctionID, open_a.AuctionStatus AS OpenAuctionStatus,
                   CONCAT(e.FirstName, ' ', e.LastName) AS ApprovedByName
            FROM VEHICLE v {_OPEN_AUCTION}
            LEFT JOIN EMPLOYEE e ON e.EmployeeID = v.ApprovedByEmployeeID
            WHERE v.VehicleID = %s""",
        (today_et(), vehicle_id),
    )


def validate(form, existing=None):
    """Vehicle Data (form 5.6) -> (clean values, errors by field)."""
    clean, errors = {}, {}
    clean["VIN"], errors["VIN"] = v.validate_vin(form.get("VIN"))
    clean["Make"], errors["Make"] = v.validate_text(form.get("Make"), "make_required", "Make", 30)
    clean["Model"], errors["Model"] = v.validate_text(form.get("Model"), "model_required", "Model", 40)
    clean["ModelYear"], errors["ModelYear"] = v.validate_model_year(form.get("ModelYear"))
    clean["Mileage"], errors["Mileage"] = v.validate_mileage(form.get("Mileage"))
    color = v.clean(form.get("ExteriorColor"))
    clean["ExteriorColor"] = color or None
    errors["ExteriorColor"] = v.message("color_long") if len(color) > 20 else None
    clean["ConditionGrade"], errors["ConditionGrade"] = v.validate_condition(form.get("ConditionGrade"))
    clean["DateAcquired"], errors["DateAcquired"] = v.validate_date_acquired(form.get("DateAcquired"))
    clean["AskingPrice"], errors["AskingPrice"] = v.validate_money(form.get("AskingPrice"), "asking_price")
    clean["BuyersGuideURL"], errors["BuyersGuideURL"] = v.validate_https_url(form.get("BuyersGuideURL"), "guide_https")
    clean["PhotoURL"], errors["PhotoURL"] = v.validate_https_url(form.get("PhotoURL"), "photo_https", allow_local_photo=True)
    # ck_vehicle_eligibility: an approved vehicle must keep its Buyers Guide link.
    if existing and existing["IsAuctionEligible"] and not clean["BuyersGuideURL"] and not errors["BuyersGuideURL"]:
        errors["BuyersGuideURL"] = v.message("guide_required_eligible")
    if not errors["VIN"]:
        other = query_one("SELECT VehicleID FROM VEHICLE WHERE VIN = %s", (clean["VIN"],))
        if other and (not existing or other["VehicleID"] != existing["VehicleID"]):
            errors["VIN"] = v.message("vin_taken")
    return clean, {k: msg for k, msg in errors.items() if msg}


class DuplicateVin(Exception):
    pass


def _save(sql, params):
    try:
        return execute(sql, params)
    except pymysql.err.IntegrityError as error:
        if error.args and error.args[0] == 1062:
            raise DuplicateVin() from error
        raise


def create_vehicle(clean):
    """Vehicle Record -> D2. New vehicles start not eligible (IsAuctionEligible default 0)."""
    cols = ", ".join(FIELDS)
    marks = ", ".join(["%s"] * len(FIELDS))
    return _save(f"INSERT INTO VEHICLE ({cols}) VALUES ({marks})", tuple(clean[f] for f in FIELDS))


def update_vehicle(vehicle_id, clean):
    sets = ", ".join(f"{f} = %s" for f in FIELDS)
    _save(f"UPDATE VEHICLE SET {sets} WHERE VehicleID = %s", (*[clean[f] for f in FIELDS], vehicle_id))


def set_eligibility(vehicle_id, eligible, reserve_text, manager_id):
    """Eligibility Approval (form 5.7, UR-11). Returns errors by field ({} when saved).

    Runs in one transaction that locks the vehicle row, so a listing can't be
    created for it while approval is being removed (docs/04 section 5.8).
    """
    reserve, reserve_error = v.validate_money(reserve_text, "reserve_price", allow_blank=True)
    errors = {"ReservePrice": reserve_error} if reserve_error else {}
    with transaction() as cur:
        cur.execute("SELECT * FROM VEHICLE WHERE VehicleID = %s FOR UPDATE", (vehicle_id,))
        vehicle = cur.fetchone()
        cur.execute("""SELECT AuctionStatus FROM AUCTION WHERE VehicleID = %s
                       AND AuctionStatus IN ('Scheduled', 'Active') LIMIT 1""", (vehicle_id,))
        open_auction = cur.fetchone()
        if eligible and not vehicle["BuyersGuideURL"]:
            errors["IsAuctionEligible"] = v.message("eligibility_needs_guide")
        if not eligible and vehicle["IsAuctionEligible"] and open_auction:
            errors["IsAuctionEligible"] = v.message("eligibility_open_auction")
        if (open_auction and open_auction["AuctionStatus"] == "Active" and not reserve_error
                and reserve != vehicle["ReservePrice"]):
            errors["ReservePrice"] = v.message("reserve_locked")
        if errors:
            return errors
        if eligible:
            # ck_vehicle_eligibility: approver and approval time are recorded with the approval.
            if vehicle["IsAuctionEligible"]:
                # Already approved: only the reserve changes; the original approval stands.
                cur.execute("UPDATE VEHICLE SET ReservePrice = %s WHERE VehicleID = %s", (reserve, vehicle_id))
            else:
                cur.execute("""UPDATE VEHICLE SET IsAuctionEligible = 1, ReservePrice = %s,
                                   ApprovedByEmployeeID = %s, EligibilityApprovedAt = UTC_TIMESTAMP(6)
                               WHERE VehicleID = %s""", (reserve, manager_id, vehicle_id))
        else:
            cur.execute("UPDATE VEHICLE SET IsAuctionEligible = 0, ReservePrice = %s WHERE VehicleID = %s",
                        (reserve, vehicle_id))
    return {}
