"""Process 6.0 Generate Management Reports (UR-12, docs/04 section 6).

Date ranges are ET calendar days, applied to ClosedAt. They default to the
last 90 days. Days on lot is calculated, never stored (docs/02 2.5).
Grouping by month happens here in Python, in ET, because the MySQL server
may not have its time zone tables loaded.
"""

from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal

from app.db import query_all
from app.services.timeutil import APP_TZ, format_date, to_et, today_et

DEFAULT_DAYS = 90
SELL_THROUGH_TARGET = Decimal("0.60")  # objective 4: 60% of auctions sell
MESSAGES = {
    "date_format": "Enter a date like 2026-12-01.",
    "date_order": "The start date must be on or before the end date.",
    "min_days": "Minimum days on lot must be a whole number from 0 to 9999.",
}


def _parse_day(text):
    try:
        return datetime.strptime(text.strip(), "%Y-%m-%d").date()
    except ValueError:
        return None


def parse_range(args):
    """(start, end, errors) as ET dates from ?start=&end=; bad values fall back to the default."""
    today = today_et()
    start, end = today - timedelta(days=DEFAULT_DAYS), today
    errors = {}
    for key in ("start", "end"):
        raw = (args.get(key) or "").strip()
        if raw:
            day = _parse_day(raw)
            if day is None:
                errors[key] = MESSAGES["date_format"]
            elif key == "start":
                start = day
            else:
                end = day
    if not errors and start > end:
        errors["start"] = MESSAGES["date_order"]
        start, end = today - timedelta(days=DEFAULT_DAYS), today
    return start, end, errors


def utc_bounds(start, end):
    """ET days [start, end] -> naive UTC [from, to) for comparing with ClosedAt."""
    def utc(day):
        return datetime.combine(day, time(0), tzinfo=APP_TZ).astimezone(timezone.utc).replace(tzinfo=None)
    return utc(start), utc(end + timedelta(days=1))


def range_label(start, end):
    return f"{format_date(start)} to {format_date(end)} (ET)"


# ---- 6.1 Active Auctions --------------------------------------------------------------

def active_auctions():
    rows = query_all(
        """SELECT a.AuctionID, a.AuctionStatus, a.OpenDateTime, a.CloseDateTime, a.StartingPrice, a.CurrentHighBid,
                  v.ModelYear, v.Make, v.Model, v.ReservePrice,
                  (SELECT COUNT(*) FROM BID b WHERE b.AuctionID = a.AuctionID) AS BidCount
           FROM AUCTION a JOIN VEHICLE v ON v.VehicleID = a.VehicleID
           WHERE a.AuctionStatus IN ('Scheduled', 'Active')
           ORDER BY a.CloseDateTime ASC, a.AuctionID""")
    for r in rows:
        if r["ReservePrice"] is None:
            r["ReserveMet"] = "No reserve"
        elif r["CurrentHighBid"] is not None and r["CurrentHighBid"] >= r["ReservePrice"]:
            r["ReserveMet"] = "Yes"
        else:
            r["ReserveMet"] = "No"
    return rows


# ---- 6.2 Completed Auctions: starting vs final price -------------------------------------

def completed_auctions(start, end):
    lo, hi = utc_bounds(start, end)
    rows = query_all(
        """SELECT a.AuctionID, a.AuctionStatus, a.ClosedAt, a.StartingPrice, a.FinalPrice,
                  v.ModelYear, v.Make, v.Model,
                  c.FirstName, c.LastName
           FROM AUCTION a JOIN VEHICLE v ON v.VehicleID = a.VehicleID
           LEFT JOIN BID b ON b.AuctionID = a.AuctionID AND b.BidStatus IN ('Won', 'Second Chance')
           LEFT JOIN CUSTOMER c ON c.CustomerID = b.CustomerID
           WHERE a.AuctionStatus IN ('Sold', 'No Qualifying Bid') AND a.ClosedAt >= %s AND a.ClosedAt < %s
           ORDER BY a.ClosedAt DESC, a.AuctionID DESC""", (lo, hi))
    sold = []
    for r in rows:
        if r["AuctionStatus"] == "Sold" and r["FinalPrice"] is not None:
            r["Difference"] = r["FinalPrice"] - r["StartingPrice"]
            r["DifferencePct"] = r["Difference"] / r["StartingPrice"] * 100
            sold.append(r)
        else:
            r["Difference"] = r["DifferencePct"] = None
    totals = {
        "count": len(rows),
        "sold": len(sold),
        "total_final": sum((r["FinalPrice"] for r in sold), Decimal("0")),
        "avg_pct": (sum(r["DifferencePct"] for r in sold) / len(sold)) if sold else None,
    }
    return rows, totals


# ---- 6.3 Auction Performance: days to sale and sell-through -------------------------------

def performance(start, end):
    lo, hi = utc_bounds(start, end)
    rows = query_all(
        """SELECT a.AuctionID, a.AuctionStatus, a.ClosedAt, v.DateAcquired,
                  DATEDIFF(a.ClosedAt, v.DateAcquired) AS DaysToSale
           FROM AUCTION a JOIN VEHICLE v ON v.VehicleID = a.VehicleID
           WHERE a.AuctionStatus IN ('Sold', 'No Qualifying Bid') AND a.ClosedAt >= %s AND a.ClosedAt < %s
           ORDER BY a.ClosedAt""", (lo, hi))
    # Cancelled auctions never ran to closing, so they are left out of sell-through.

    def measure(group):
        sold = [r for r in group if r["AuctionStatus"] == "Sold"]
        closed = len(group)
        rate = Decimal(len(sold)) / closed if closed else None
        days = (Decimal(sum(r["DaysToSale"] for r in sold)) / len(sold)) if sold else None
        return {"closed": closed, "sold": len(sold), "nqb": closed - len(sold), "rate": rate, "avg_days": days}

    overall = measure(rows)
    overall["target"] = SELL_THROUGH_TARGET
    overall["met"] = overall["rate"] is not None and overall["rate"] >= SELL_THROUGH_TARGET
    months = {}
    for r in rows:
        et = to_et(r["ClosedAt"])
        months.setdefault((et.year, et.month), []).append(r)
    by_month = [{"label": date(y, m, 1).strftime("%B %Y"), **measure(group)}
                for (y, m), group in sorted(months.items())]
    return overall, by_month


# ---- 6.4 Aging Inventory ----------------------------------------------------------------------

AGING_HIGHLIGHT = 60


def parse_aging(args):
    raw = (args.get("min_days") or "45").strip()
    eligible_only = bool(args.get("eligible"))
    if raw.isdigit() and int(raw) <= 9999:
        return int(raw), eligible_only, {}
    return 45, eligible_only, {"min_days": MESSAGES["min_days"]}


def aging_inventory(min_days=45, eligible_only=False):
    """Vehicles still in inventory (no Sold auction), longest on the lot first."""
    today = today_et()
    return query_all(
        f"""SELECT v.VehicleID, v.VIN, v.ModelYear, v.Make, v.Model, v.DateAcquired, v.AskingPrice,
                   v.IsAuctionEligible, v.ReservePrice,
                   DATEDIFF(%s, v.DateAcquired) AS DaysOnLot,
                   (SELECT a.AuctionStatus FROM AUCTION a WHERE a.VehicleID = v.VehicleID
                      AND a.AuctionStatus IN ('Scheduled', 'Active') LIMIT 1) AS OpenAuction,
                   (SELECT COUNT(*) FROM AUCTION a WHERE a.VehicleID = v.VehicleID
                      AND a.AuctionStatus IN ('Sold', 'No Qualifying Bid', 'Closed')) AS TimesAuctioned
            FROM VEHICLE v
            WHERE NOT EXISTS (SELECT 1 FROM AUCTION s WHERE s.VehicleID = v.VehicleID AND s.AuctionStatus = 'Sold')
              AND DATEDIFF(%s, v.DateAcquired) >= %s
              {"AND v.IsAuctionEligible = 1" if eligible_only else ""}
            ORDER BY DaysOnLot DESC, v.VehicleID""", (today, today, min_days))
