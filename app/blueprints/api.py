"""JSON for the auction page's live updates (docs/04 sections 4.1 and 7.4)."""

from flask import Blueprint, abort, g, jsonify

from app.services import bidding, closing, listings
from app.templating import money

bp = Blueprint("api", __name__, url_prefix="/api")


def _iso(dt):
    """Naive UTC datetime -> '2026-12-02T20:15:03.123Z' (what JavaScript's Date parses)."""
    return dt.strftime("%Y-%m-%dT%H:%M:%S.") + f"{dt.microsecond // 1000:03d}Z" if dt else None


def _amount(value):
    return None if value is None else f"{value:.2f}"


@bp.get("/auctions/<int:auction_id>/status")
def auction_status(auction_id):
    """Auction status for polling every 5 s (3.4, 4.2; UR-3, UR-5).

    Syncs on load like the detail page: an auction past its open time is
    activated and one past its close time is closed before answering.
    """
    closing.sync_auction(auction_id)
    a = listings.get_auction(auction_id)
    if not a:
        abort(404)
    viewer = None
    if g.user and g.user["kind"] == "customer":
        row = bidding.standing(auction_id, g.user["id"])
        viewer = row["BidStatus"] if row else None
    high = a["CurrentHighBid"]
    response = jsonify(
        auction_id=a["AuctionID"],
        status=a["Status"],
        current_high_bid=_amount(high),
        current_high_bid_display=money(high if high is not None else a["StartingPrice"]),
        has_bids=high is not None,
        min_next_bid=_amount(a["MinNextBid"]),
        min_next_bid_display=money(a["MinNextBid"]),
        close_utc=_iso(a["CloseDateTime"]),
        server_now_utc=_iso(a["ServerNow"]),
        bid_count=a["BidCount"],
        viewer_standing=viewer,
    )
    response.headers["Cache-Control"] = "no-store"
    return response
