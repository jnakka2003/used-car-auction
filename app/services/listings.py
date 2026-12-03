"""Process 3.0 Manage Auction Listings (docs/02 section 1.3.1).

3.1 Validate Listing Request and 3.2 Record Auction Listing (staff), 3.3
Search Auction Listings and 3.4 Display Listing Details (customers).

"Live" means bidding is open right now by the server clock:
OpenDateTime <= now < CloseDateTime, and the status is Active, or still
Scheduled because the job hasn't activated it yet (activate-on-load,
docs/04 section 7.2). An Active auction whose close time has passed is
never shown as live, even before the closing job has run.
"""

from datetime import datetime, timezone
from decimal import Decimal

from app.db import query_all, query_one, transaction
from app.services import validators as v
from app.services.timeutil import parse_et_input, today_et

_CARD_COLUMNS = """
    a.AuctionID, a.AuctionStatus, a.StartingPrice, a.CurrentHighBid,
    a.MinBidIncrement, a.OpenDateTime, a.CloseDateTime,
    v.VehicleID, v.Make, v.Model, v.ModelYear, v.Mileage, v.ConditionGrade,
    v.ExteriorColor, v.PhotoURL,
    (SELECT COUNT(*) FROM BID b WHERE b.AuctionID = a.AuctionID) AS BidCount
"""

_LIVE = """
    (a.AuctionStatus = 'Active'
     OR (a.AuctionStatus = 'Scheduled' AND a.OpenDateTime <= UTC_TIMESTAMP(6)))
    AND a.CloseDateTime > UTC_TIMESTAMP(6)
"""


def featured_auctions(limit=6):
    """Live auctions, ending soonest first."""
    return query_all(
        f"""SELECT {_CARD_COLUMNS},
                   TIMESTAMPDIFF(SECOND, UTC_TIMESTAMP(6), a.CloseDateTime) AS SecondsLeft
            FROM AUCTION a JOIN VEHICLE v ON v.VehicleID = a.VehicleID
            WHERE {_LIVE}
            ORDER BY a.CloseDateTime ASC, a.AuctionID ASC
            LIMIT %s""",
        (limit,),
    )


def upcoming_auctions(limit=3):
    """Scheduled auctions that haven't opened yet, opening soonest first."""
    return query_all(
        f"""SELECT {_CARD_COLUMNS},
                   TIMESTAMPDIFF(SECOND, UTC_TIMESTAMP(6), a.OpenDateTime) AS SecondsUntilOpen
            FROM AUCTION a JOIN VEHICLE v ON v.VehicleID = a.VehicleID
            WHERE a.AuctionStatus = 'Scheduled' AND a.OpenDateTime > UTC_TIMESTAMP(6)
            ORDER BY a.OpenDateTime ASC, a.AuctionID ASC
            LIMIT %s""",
        (limit,),
    )


def live_summary():
    """Counts for the homepage, plus the server time they were read at."""
    return query_one(
        f"""SELECT
              (SELECT COUNT(*) FROM AUCTION a WHERE {_LIVE}) AS LiveCount,
              (SELECT COUNT(*) FROM AUCTION a WHERE {_LIVE}
                 AND a.CloseDateTime <= UTC_TIMESTAMP(6) + INTERVAL 1 DAY) AS EndingWithinDay,
              (SELECT COUNT(*) FROM AUCTION a
                 WHERE a.AuctionStatus = 'Scheduled' AND a.OpenDateTime > UTC_TIMESTAMP(6)) AS UpcomingCount,
              UTC_TIMESTAMP(6) AS ServerNow"""
    )


def setting_value(name, default=None):
    """Read one SYSTEM_SETTING value (D6)."""
    row = query_one(
        "SELECT SettingValue FROM SYSTEM_SETTING WHERE SettingName = %s", (name,)
    )
    return row["SettingValue"] if row else default


# ---- 3.4 Display Listing Details ------------------------------------------------

def effective_status(row):
    """The status a person should see right now (activate-on-load, docs/04 7.2):
    a Scheduled auction past its open time reads as Active. Closing an
    expired Active auction is the closing job's (step 9)."""
    if row["AuctionStatus"] == "Scheduled" and row["OpenDateTime"] <= row["ServerNow"]:
        return "Active"
    return row["AuctionStatus"]


def min_next_bid(row):
    """Rule R5's threshold: StartingPrice for the first bid, otherwise
    CurrentHighBid + MinBidIncrement (docs/02 section 1.3.2)."""
    if row["CurrentHighBid"] is None:
        return row["StartingPrice"]
    return row["CurrentHighBid"] + row["MinBidIncrement"]


def get_auction(auction_id):
    """Auction Listing Details (3.4): the auction, its vehicle and its bid count."""
    row = query_one(
        f"""SELECT {_CARD_COLUMNS}, a.CreatedByEmployeeID, a.FinalPrice, a.ClosedAt, a.CreatedAt,
                   v.VIN, v.BuyersGuideURL, v.AskingPrice, v.ReservePrice,
                   UTC_TIMESTAMP(6) AS ServerNow,
                   TIMESTAMPDIFF(SECOND, UTC_TIMESTAMP(6), a.CloseDateTime) AS SecondsLeft,
                   TIMESTAMPDIFF(SECOND, UTC_TIMESTAMP(6), a.OpenDateTime) AS SecondsUntilOpen
            FROM AUCTION a JOIN VEHICLE v ON v.VehicleID = a.VehicleID
            WHERE a.AuctionID = %s""",
        (auction_id,),
    )
    if row:
        row["Status"] = effective_status(row)
        row["MinNextBid"] = min_next_bid(row)
    return row


# ---- 3.3 Search Auction Listings ------------------------------------------------

SORTS = {
    "ending": ("Ending soonest", "a.CloseDateTime ASC"),
    "price-low": ("Lowest price", "COALESCE(a.CurrentHighBid, a.StartingPrice) ASC"),
    "price-high": ("Highest price", "COALESCE(a.CurrentHighBid, a.StartingPrice) DESC"),
    "newest": ("Newest year", "v.ModelYear DESC"),
    "mileage": ("Lowest mileage", "v.Mileage ASC"),
}
PAGE_SIZE = 12


def live_makes():
    return [r["Make"] for r in query_all(
        f"SELECT DISTINCT v.Make FROM AUCTION a JOIN VEHICLE v ON v.VehicleID = a.VehicleID WHERE {_LIVE} ORDER BY v.Make")]


def parse_filters(args):
    """Search Criteria (form 5.3) -> (filters, errors). An invalid filter shows
    its message and is ignored."""
    f, errors = {}, {}
    max_year = today_et().year + 1
    f["make"] = v.clean(args.get("make")) or None
    f["model"] = v.clean(args.get("model"))[:40] or None
    for key in ("year_from", "year_to"):
        text = v.clean(args.get(key))
        if text:
            if text.isdigit() and 1980 <= int(text) <= max_year:
                f[key] = int(text)
            else:
                errors[key] = v.message("year_range", max_year=max_year)
    if f.get("year_from") and f.get("year_to") and f["year_from"] > f["year_to"]:
        errors["year_from"] = "Year from must be the same as or earlier than Year to."
        f.pop("year_from"); f.pop("year_to")
    for key in ("price_min", "price_max"):
        text = v.clean(args.get(key))
        if text:
            amount = v.parse_money(text)
            if amount is None:
                errors[key] = "Enter a price in dollars, like 15000."
            else:
                f[key] = amount
    if f.get("price_min") is not None and f.get("price_max") is not None and f["price_min"] >= f["price_max"]:
        errors["price_min"] = "Minimum price must be less than maximum price."
        f.pop("price_min"); f.pop("price_max")
    text = v.clean(args.get("mileage_max")).replace(",", "")
    if text:
        if text.isdigit() and int(text) <= 999999:
            f["mileage_max"] = int(text)
        else:
            errors["mileage_max"] = v.message("mileage_range")
    f["sort"] = args.get("sort") if args.get("sort") in SORTS else "ending"
    try:
        f["page"] = max(1, int(args.get("page", 1)))
    except ValueError:
        f["page"] = 1
    return f, errors


def search(f):
    """Matching Auctions: live auctions that pass every valid filter."""
    where, params = [_LIVE], []
    if f.get("make"):
        where.append("v.Make = %s"); params.append(f["make"])
    if f.get("model"):
        where.append("v.Model LIKE %s"); params.append(f"%{f['model']}%")
    if f.get("year_from"):
        where.append("v.ModelYear >= %s"); params.append(f["year_from"])
    if f.get("year_to"):
        where.append("v.ModelYear <= %s"); params.append(f["year_to"])
    if f.get("price_min") is not None:
        where.append("COALESCE(a.CurrentHighBid, a.StartingPrice) >= %s"); params.append(f["price_min"])
    if f.get("price_max") is not None:
        where.append("COALESCE(a.CurrentHighBid, a.StartingPrice) <= %s"); params.append(f["price_max"])
    if f.get("mileage_max") is not None:
        where.append("v.Mileage <= %s"); params.append(f["mileage_max"])
    clause = " AND ".join(f"({w})" for w in where)
    total = query_one(f"SELECT COUNT(*) AS n FROM AUCTION a JOIN VEHICLE v ON v.VehicleID = a.VehicleID WHERE {clause}",
                      tuple(params))["n"]
    order = SORTS[f["sort"]][1]
    rows = query_all(
        f"""SELECT {_CARD_COLUMNS}, TIMESTAMPDIFF(SECOND, UTC_TIMESTAMP(6), a.CloseDateTime) AS SecondsLeft
            FROM AUCTION a JOIN VEHICLE v ON v.VehicleID = a.VehicleID
            WHERE {clause} ORDER BY {order}, a.AuctionID LIMIT %s OFFSET %s""",
        (*params, PAGE_SIZE, (f["page"] - 1) * PAGE_SIZE),
    )
    return rows, total


# ---- Staff: listings --------------------------------------------------------------

STAFF_FILTERS = ("all", "Scheduled", "Active", "Closed", "Sold", "No Qualifying Bid", "Cancelled")


def staff_auctions(status="all"):
    where, params = "", ()
    if status in STAFF_FILTERS[1:]:
        where, params = "WHERE a.AuctionStatus = %s", (status,)
    rows = query_all(
        f"""SELECT {_CARD_COLUMNS}, a.FinalPrice, UTC_TIMESTAMP(6) AS ServerNow
            FROM AUCTION a JOIN VEHICLE v ON v.VehicleID = a.VehicleID {where}
            ORDER BY FIELD(a.AuctionStatus, 'Active', 'Scheduled', 'Closed', 'Sold', 'No Qualifying Bid', 'Cancelled'),
                     a.CloseDateTime ASC""",
        params,
    )
    for r in rows:
        r["Status"] = effective_status(r)
    return rows


def listable_vehicles(include_id=None):
    """Vehicles a listing can name: approved for auction, with no Scheduled or
    Active auction (3.1). include_id keeps the auction's own vehicle on edit."""
    return query_all(
        """SELECT v.VehicleID, v.ModelYear, v.Make, v.Model, v.VIN FROM VEHICLE v
           WHERE v.IsAuctionEligible = 1
             AND (v.VehicleID = %s OR NOT EXISTS (
                  SELECT 1 FROM AUCTION a WHERE a.VehicleID = v.VehicleID
                  AND a.AuctionStatus IN ('Scheduled', 'Active')))
           ORDER BY v.Make, v.Model""",
        (include_id or 0,),
    )


def default_increment():
    value = setting_value("DefaultBidIncrement", "100.00")
    return v.parse_money(value) or Decimal("100.00")


MESSAGES = {
    "vehicle_not_eligible": "This vehicle isn't approved for auction.",
    "vehicle_has_open_auction": "This vehicle already has a scheduled or active auction.",
    "vehicle_required": "Choose a vehicle.",
    "starting_price": "Starting price must be more than $0.00.",
    "increment": "Minimum bid increment must be between $1.00 and $999,999.99.",
    "open_required": "Enter when bidding opens.",
    "close_required": "Enter when bidding closes.",
    "close_after_open": "Closing time must be after opening time.",
    "close_future": "Closing time must be in the future.",
    "edit_scheduled_only": "Only scheduled auctions can be edited.",
    "cancel_has_bids": "This auction already has bids and can't be cancelled.",
    "cancel_status": "Only scheduled or active auctions can be cancelled.",
}


def validate_listing(form):
    """3.1 Validate Listing Request (form 5.8): the vehicle checks run again
    under a row lock when the listing is saved."""
    clean, errors = {}, {}
    vehicle = v.clean(form.get("VehicleID"))
    if not vehicle.isdigit():
        errors["VehicleID"] = MESSAGES["vehicle_required"]
    else:
        clean["VehicleID"] = int(vehicle)
    clean["StartingPrice"], errors["StartingPrice"] = v.validate_money(
        form.get("StartingPrice"), "asking_price", minimum=Decimal("0.01"))
    if errors["StartingPrice"]:
        errors["StartingPrice"] = MESSAGES["starting_price"]
    if v.clean(form.get("MinBidIncrement")):
        inc = v.parse_money(form.get("MinBidIncrement"))
        if inc is None or not Decimal("1.00") <= inc <= Decimal("999999.99"):
            errors["MinBidIncrement"] = MESSAGES["increment"]
        clean["MinBidIncrement"] = inc
    else:
        clean["MinBidIncrement"] = default_increment()  # 3.1: Default Bid Increment from D6
    clean["OpenDateTime"] = parse_et_input(form.get("OpenDateTime") or "")
    clean["CloseDateTime"] = parse_et_input(form.get("CloseDateTime") or "")
    if clean["OpenDateTime"] is None:
        errors["OpenDateTime"] = MESSAGES["open_required"]
    if clean["CloseDateTime"] is None:
        errors["CloseDateTime"] = MESSAGES["close_required"]
    elif clean["OpenDateTime"] and clean["CloseDateTime"] <= clean["OpenDateTime"]:
        errors["CloseDateTime"] = MESSAGES["close_after_open"]
    elif clean["CloseDateTime"] <= datetime.now(timezone.utc).replace(tzinfo=None):
        errors["CloseDateTime"] = MESSAGES["close_future"]
    return clean, {k: m for k, m in errors.items() if m}


def _check_vehicle(cur, vehicle_id, auction_id=None):
    """Lock the vehicle row and re-check 3.1 (eligible, no other open auction)."""
    cur.execute("SELECT IsAuctionEligible FROM VEHICLE WHERE VehicleID = %s FOR UPDATE", (vehicle_id,))
    vehicle = cur.fetchone()
    if not vehicle or not vehicle["IsAuctionEligible"]:
        return MESSAGES["vehicle_not_eligible"]
    cur.execute("""SELECT 1 FROM AUCTION WHERE VehicleID = %s AND AuctionStatus IN ('Scheduled', 'Active')
                   AND AuctionID <> %s LIMIT 1""", (vehicle_id, auction_id or 0))
    if cur.fetchone():
        return MESSAGES["vehicle_has_open_auction"]
    return None


def create_listing(clean, employee_id):
    """3.2 Record Auction Listing. Returns (auction_id, status, error)."""
    with transaction() as cur:
        error = _check_vehicle(cur, clean["VehicleID"])
        if error:
            return None, None, error
        cur.execute("SELECT UTC_TIMESTAMP(6) AS now")
        status = "Scheduled" if clean["OpenDateTime"] > cur.fetchone()["now"] else "Active"
        cur.execute(
            """INSERT INTO AUCTION (VehicleID, CreatedByEmployeeID, StartingPrice, MinBidIncrement,
                                    OpenDateTime, CloseDateTime, AuctionStatus)
               VALUES (%s, %s, %s, %s, %s, %s, %s)""",
            (clean["VehicleID"], employee_id, clean["StartingPrice"], clean["MinBidIncrement"],
             clean["OpenDateTime"], clean["CloseDateTime"], status))
        return cur.lastrowid, status, None


def update_listing(auction_id, clean):
    """Edit a listing: only while Scheduled (docs/04 5.8). Returns (status, error)."""
    with transaction() as cur:
        cur.execute("SELECT *, UTC_TIMESTAMP(6) AS ServerNow FROM AUCTION WHERE AuctionID = %s FOR UPDATE",
                    (auction_id,))
        auction = cur.fetchone()
        # A Scheduled auction past its open time is already live (activate-on-load).
        if not auction or effective_status(auction) != "Scheduled":
            return None, MESSAGES["edit_scheduled_only"]
        error = _check_vehicle(cur, clean["VehicleID"], auction_id)
        if error:
            return None, error
        cur.execute("SELECT UTC_TIMESTAMP(6) AS now")
        status = "Scheduled" if clean["OpenDateTime"] > cur.fetchone()["now"] else "Active"
        cur.execute(
            """UPDATE AUCTION SET VehicleID = %s, StartingPrice = %s, MinBidIncrement = %s,
                                  OpenDateTime = %s, CloseDateTime = %s, AuctionStatus = %s
               WHERE AuctionID = %s""",
            (clean["VehicleID"], clean["StartingPrice"], clean["MinBidIncrement"],
             clean["OpenDateTime"], clean["CloseDateTime"], status, auction_id))
        return status, None


def cancel_listing(auction_id):
    """Cancel: Scheduled, or Active with no accepted bid, checked under the
    auction row lock so a bid can't slip in first (docs/02 1.3.3). Returns an
    error message or None."""
    with transaction() as cur:
        cur.execute("SELECT AuctionStatus, CurrentHighBid FROM AUCTION WHERE AuctionID = %s FOR UPDATE",
                    (auction_id,))
        auction = cur.fetchone()
        if not auction or auction["AuctionStatus"] not in ("Scheduled", "Active"):
            return MESSAGES["cancel_status"]
        if auction["CurrentHighBid"] is not None:
            return MESSAGES["cancel_has_bids"]
        cur.execute("UPDATE AUCTION SET AuctionStatus = 'Cancelled' WHERE AuctionID = %s", (auction_id,))
    return None


# ---- Staff dashboard (docs/04 section 4.2) ---------------------------------------------------

def dashboard():
    """Counts plus the three work lists: closing today, recently closed (each
    needs its closing summary read and the buyer called) and second chance
    offers waiting for the customer."""
    from app.services.timeutil import APP_TZ

    counts = query_one(
        f"""SELECT
              (SELECT COUNT(*) FROM AUCTION a WHERE {_LIVE}) AS Live,
              (SELECT COUNT(*) FROM AUCTION a WHERE a.AuctionStatus = 'Scheduled' AND a.OpenDateTime > UTC_TIMESTAMP(6)) AS Scheduled,
              (SELECT COUNT(*) FROM AUCTION a WHERE a.AuctionStatus IN ('Sold', 'No Qualifying Bid')
                 AND a.ClosedAt >= UTC_TIMESTAMP(6) - INTERVAL 7 DAY) AS ClosedWeek,
              (SELECT COUNT(*) FROM VEHICLE v WHERE v.IsAuctionEligible = 1 AND NOT EXISTS (
                 SELECT 1 FROM AUCTION a WHERE a.VehicleID = v.VehicleID
                 AND a.AuctionStatus IN ('Scheduled', 'Active', 'Sold'))) AS ReadyToList""")
    # "Today" is the ET calendar day: from now until the next ET midnight.
    now_et = datetime.now(timezone.utc).astimezone(APP_TZ)
    midnight_et = now_et.replace(hour=0, minute=0, second=0, microsecond=0)
    from datetime import timedelta
    end_utc = (midnight_et + timedelta(days=1)).astimezone(timezone.utc).replace(tzinfo=None)
    closing_today = query_all(
        f"""SELECT {_CARD_COLUMNS}, TIMESTAMPDIFF(SECOND, UTC_TIMESTAMP(6), a.CloseDateTime) AS SecondsLeft
            FROM AUCTION a JOIN VEHICLE v ON v.VehicleID = a.VehicleID
            WHERE {_LIVE} AND a.CloseDateTime < %s ORDER BY a.CloseDateTime""", (end_utc,))
    recently_closed = query_all(
        f"""SELECT {_CARD_COLUMNS}, a.FinalPrice, a.ClosedAt
            FROM AUCTION a JOIN VEHICLE v ON v.VehicleID = a.VehicleID
            WHERE a.AuctionStatus IN ('Closed', 'Sold', 'No Qualifying Bid')
              AND a.ClosedAt >= UTC_TIMESTAMP(6) - INTERVAL 7 DAY
            ORDER BY a.ClosedAt DESC""")
    second_chance = query_all(
        f"""SELECT {_CARD_COLUMNS}, a.FinalPrice, a.ClosedAt, c.FirstName, c.LastName
            FROM AUCTION a JOIN VEHICLE v ON v.VehicleID = a.VehicleID
            JOIN BID b ON b.AuctionID = a.AuctionID AND b.BidStatus = 'Second Chance'
            JOIN CUSTOMER c ON c.CustomerID = b.CustomerID
            WHERE a.AuctionStatus = 'Sold' ORDER BY a.ClosedAt DESC""")
    return {"counts": counts, "closing_today": closing_today, "recently_closed": recently_closed,
            "second_chance": second_chance}
