"""The customer's own pages (docs/04 section 4.1): My bids (UR-5, report 6.7)."""

from flask import Blueprint, g, render_template

from app.auth import customer_required
from app.db import query_all
from app.services import closing

bp = Blueprint("account", __name__, url_prefix="/account")

# A customer's standing on an auction is their best bid's status, in this order.
_STANDING_ORDER = "'Won', 'Second Chance', 'Leading', 'Reserve Not Met', 'Declined', 'Outbid'"


def bid_rows(customer_id):
    """One row per auction the customer bid on: their highest bid, their standing,
    the current high bid and the auction's status. Active first (ending soonest),
    then the most recently closed (docs/04 6.7)."""
    return query_all(
        f"""SELECT a.AuctionID, a.AuctionStatus, a.CurrentHighBid, a.FinalPrice, a.CloseDateTime, a.ClosedAt,
                   v.ModelYear, v.Make, v.Model,
                   MAX(b.BidAmount) AS MyHighest, COUNT(*) AS MyBidCount,
                   (SELECT b2.BidStatus FROM BID b2 WHERE b2.AuctionID = a.AuctionID AND b2.CustomerID = %s
                    ORDER BY FIELD(b2.BidStatus, {_STANDING_ORDER}), b2.BidAmount DESC LIMIT 1) AS Standing,
                   TIMESTAMPDIFF(SECOND, UTC_TIMESTAMP(6), a.CloseDateTime) AS SecondsLeft
            FROM BID b
            JOIN AUCTION a ON a.AuctionID = b.AuctionID
            JOIN VEHICLE v ON v.VehicleID = a.VehicleID
            WHERE b.CustomerID = %s
            GROUP BY a.AuctionID
            ORDER BY (a.AuctionStatus = 'Active') DESC,
                     CASE WHEN a.AuctionStatus = 'Active' THEN a.CloseDateTime END ASC,
                     COALESCE(a.ClosedAt, a.CloseDateTime) DESC""",
        (customer_id, customer_id),
    )


@bp.get("/bids")
@customer_required
def my_bids():
    rows = bid_rows(g.user["id"])
    # Sync-on-load (docs/04 7.2): an auction that has passed its open or close
    # time is brought up to date before it is shown.
    stale = [r["AuctionID"] for r in rows if r["AuctionStatus"] in ("Scheduled", "Active") and r["SecondsLeft"] <= 0]
    for auction_id in stale:
        closing.sync_auction(auction_id)
    if stale:
        rows = bid_rows(g.user["id"])
    return render_template("account/my_bids.html", rows=rows)
