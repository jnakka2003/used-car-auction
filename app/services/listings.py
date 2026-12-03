"""Process 3.0 Manage Auction Listings (docs/02 section 1.3.1).

So far only the read-only queries the homepage needs (3.3 Search Auction
Listings, for featured auctions). Create/edit/cancel arrive in build step 7.

"Live" means bidding is open right now by the server clock:
OpenDateTime <= now < CloseDateTime, and the status is Active, or still
Scheduled because the job hasn't activated it yet (activate-on-load,
docs/04 section 7.2). An Active auction whose close time has passed is
never shown as live, even before the closing job has run.
"""

from app.db import query_all, query_one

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
