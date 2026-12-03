"""Process 4.0 Process Bids (docs/02 section 1.3.2, docs/04 section 7.1).

4.1 Receive Bid checks who is bidding (R1, R2). 4.2 Validate Bid Amount locks
the auction row and checks R3 to R5 against the latest high bid, so two bids
sent at the same moment are judged one after the other. 4.3 Record Accepted
Bid saves it with the server's timestamp and marks the previous leader
Outbid. A rejected bid changes nothing and is not stored (D4 holds accepted
bids only); it is logged with its rule.
"""

import logging
from decimal import Decimal

import pymysql

from app.db import get_db, query_one
from app.services.closing import close_locked_auction
from app.services.timeutil import format_et

log = logging.getLogger("app.bidding")

STAFF_ROLES = ("Sales Staff", "Sales Manager")
RULE_MESSAGES = {
    "R1": "Your account can’t place bids right now. Please contact the dealership.",
    "R2": "Walk-in bids must be entered by an active staff account.",
    "R3": "This auction is not open for bidding.",
    "R4": "Bidding closed at {close}.",
    "R5": "Your bid must be at least ${minimum:,.2f}.",
}
RETRYABLE = (1213, 1205)  # deadlock, lock wait timeout: retried once (docs/04 7.2)


class BidResult(dict):
    """accepted, rule, message, min_next, bid_id, amount, previous_leader, closed."""

    @property
    def accepted(self):
        return self["accepted"]


def _reject(rule, auction_id, customer_id, source, amount, **extra):
    """A rejected bid: logged with its rule (docs/02 1.3.2), never stored."""
    log.info("BID_REJECTED rule=%s auction=%s customer=%s source=%s amount=%s",
             rule, auction_id, customer_id, source, amount)
    message = RULE_MESSAGES[rule].format(**extra.pop("fmt", {}))
    return BidResult(accepted=False, rule=rule, message=message, **extra)


def min_next_bid(auction):
    """R5's threshold: StartingPrice for the first bid, otherwise
    CurrentHighBid + MinBidIncrement."""
    if auction["CurrentHighBid"] is None:
        return auction["StartingPrice"]
    return auction["CurrentHighBid"] + auction["MinBidIncrement"]


def place_bid(auction_id, customer_id, amount, source="Online", employee_id=None, conn=None):
    """Try one bid. Returns a BidResult; never raises for a rule failure."""
    amount = Decimal(amount).quantize(Decimal("0.01"))
    for attempt in (1, 2):
        try:
            return _place_bid_once(auction_id, customer_id, amount, source, employee_id, conn)
        except pymysql.err.OperationalError as error:
            if attempt == 2 or not error.args or error.args[0] not in RETRYABLE:
                raise
            log.warning("BID_RETRY auction=%s reason=%s", auction_id, error.args[0])


def _place_bid_once(auction_id, customer_id, amount, source, employee_id, conn):
    conn = conn or get_db()

    # ---- 4.1 Receive Bid -------------------------------------------------------
    # R1: the bidder is an active customer who has accepted the bidder terms.
    bidder = query_one("SELECT IsActive, TermsAcceptedAt FROM CUSTOMER WHERE CustomerID = %s",
                       (customer_id,), conn=conn)
    if not bidder or not bidder["IsActive"] or bidder["TermsAcceptedAt"] is None:
        return _reject("R1", auction_id, customer_id, source, amount)
    # R2: a walk-in bid comes from an active Sales Staff or Sales Manager account.
    if source == "Walk-In":
        staff = query_one("SELECT IsActive, RoleCode FROM EMPLOYEE WHERE EmployeeID = %s",
                          (employee_id,), conn=conn) if employee_id else None
        if not staff or not staff["IsActive"] or staff["RoleCode"] not in STAFF_ROLES:
            return _reject("R2", auction_id, customer_id, source, amount)
    else:
        employee_id = None  # ck_bid_source_employee: an online bid names no employee

    # ---- 4.2 Validate Bid Amount, under the auction row lock --------------------
    conn.begin()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM AUCTION WHERE AuctionID = %s FOR UPDATE", (auction_id,))
            auction = cur.fetchone()
            if auction is None:
                conn.rollback()
                return _reject("R3", auction_id, customer_id, source, amount)
            cur.execute("SELECT UTC_TIMESTAMP(6) AS now")
            now = cur.fetchone()["now"]

            # Activate-on-bid: a Scheduled auction whose open time has passed is
            # Active now, even if the job hasn't run (docs/04 7.1 step 6).
            if auction["AuctionStatus"] == "Scheduled" and auction["OpenDateTime"] <= now:
                cur.execute("UPDATE AUCTION SET AuctionStatus = 'Active' WHERE AuctionID = %s", (auction_id,))
                auction["AuctionStatus"] = "Active"

            # R3: the auction must be Active.
            if auction["AuctionStatus"] != "Active":
                conn.commit()  # keeps an activation that happened above, if any
                return _reject("R3", auction_id, customer_id, source, amount)

            # R4: the server clock is at or after CloseDateTime, even if the
            # closing job hasn't run. The auction is closed here (close-on-bid);
            # the close is committed, the bid is not.
            if now >= auction["CloseDateTime"]:
                outcome = close_locked_auction(cur, auction, now)
                conn.commit()
                return _reject("R4", auction_id, customer_id, source, amount,
                               fmt={"close": format_et(auction["CloseDateTime"])}, closed=outcome)

            # R5: at least the minimum next bid.
            minimum = min_next_bid(auction)
            if amount < minimum:
                conn.rollback()
                return _reject("R5", auction_id, customer_id, source, amount,
                               fmt={"minimum": minimum}, min_next=minimum)

            # ---- 4.3 Record Accepted Bid -------------------------------------------
            cur.execute("SELECT BidID, CustomerID FROM BID WHERE AuctionID = %s AND BidStatus = 'Leading'",
                        (auction_id,))
            previous = cur.fetchone()
            if previous:
                cur.execute("UPDATE BID SET BidStatus = 'Outbid' WHERE BidID = %s", (previous["BidID"],))
            cur.execute(
                """INSERT INTO BID (AuctionID, CustomerID, EnteredByEmployeeID, BidAmount, BidDateTime, BidSource, BidStatus)
                   VALUES (%s, %s, %s, %s, %s, %s, 'Leading')""",
                (auction_id, customer_id, employee_id, amount, now, source))
            bid_id = cur.lastrowid
            cur.execute("UPDATE AUCTION SET CurrentHighBid = %s WHERE AuctionID = %s", (amount, auction_id))
        conn.commit()
    except BaseException:
        conn.rollback()
        raise

    log.info("BID_ACCEPTED auction=%s customer=%s source=%s amount=%s bid=%s",
             auction_id, customer_id, source, amount, bid_id)
    return BidResult(
        accepted=True, rule=None, message=f"Bid accepted. You're the high bidder at ${amount:,.2f}.",
        bid_id=bid_id, amount=amount, min_next=amount + auction["MinBidIncrement"],
        # 4.4 Notify Outbid Bidder (step 10) uses this; raising your own bid notifies no one.
        previous_leader=previous["CustomerID"] if previous and previous["CustomerID"] != customer_id else None,
    )


def standing(auction_id, customer_id):
    """The viewer's standing on an auction (UR-5): their best bid's status, or None."""
    row = query_one(
        """SELECT BidStatus, BidAmount FROM BID WHERE AuctionID = %s AND CustomerID = %s
           ORDER BY FIELD(BidStatus, 'Won', 'Second Chance', 'Leading', 'Reserve Not Met', 'Declined', 'Outbid'),
                    BidAmount DESC LIMIT 1""",
        (auction_id, customer_id),
    )
    return row


# ---- 4.5 Provide Bid History (UR-9, docs/04 6.5) ----------------------------------------

def bid_history(auction_id):
    """Every accepted bid on an auction in ranking order: amount, highest first,
    then the earlier bid (the same order 5.2 uses to pick the winner)."""
    from app.db import query_all

    return query_all(
        """SELECT b.BidID, b.BidAmount, b.BidDateTime, b.BidSource, b.BidStatus,
                  c.CustomerID, c.FirstName, c.LastName,
                  e.FirstName AS StaffFirst, e.LastName AS StaffLast
           FROM BID b
           JOIN CUSTOMER c ON c.CustomerID = b.CustomerID
           LEFT JOIN EMPLOYEE e ON e.EmployeeID = b.EnteredByEmployeeID
           WHERE b.AuctionID = %s
           ORDER BY b.BidAmount DESC, b.BidDateTime ASC, b.BidID ASC""",
        (auction_id,),
    )
