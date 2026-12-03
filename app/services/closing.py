"""Process 5.0 Close Auctions (docs/02 section 1.3.3, docs/04 section 7.2).

close_locked_auction() is 5.1 + 5.2 for one auction whose row the caller has
already locked with SELECT ... FOR UPDATE. The bid path uses it when a bid
arrives after closing time (close-on-bid); build step 9 adds the
every-minute job, close-on-load and the notifications (5.3) around it.
"""

import logging

log = logging.getLogger("app.closing")


def close_locked_auction(cur, auction, now):
    """Close one expired Active auction inside the caller's transaction.

    Rules (docs/02 1.3.3): the auction becomes Closed with ClosedAt (5.1), then
    the bids are ranked by amount, then by BidDateTime, then BidID (the earlier
    bid wins a tie). No bids, or a top bid under the reserve, gives No
    Qualifying Bid (the top bid becomes Reserve Not Met); otherwise the top bid
    is Won, FinalPrice is recorded and the auction is Sold (5.2).
    Returns the outcome for notifications.
    """
    auction_id = auction["AuctionID"]
    # 5.1 Identify Expired Auctions: lock the listing; no bid is accepted after this.
    cur.execute("UPDATE AUCTION SET AuctionStatus = 'Closed', ClosedAt = %s WHERE AuctionID = %s",
                (now, auction_id))
    # 5.2 Determine Auction Winner.
    cur.execute("""SELECT BidID, CustomerID, BidAmount FROM BID WHERE AuctionID = %s
                   ORDER BY BidAmount DESC, BidDateTime ASC, BidID ASC LIMIT 1""", (auction_id,))
    top = cur.fetchone()
    cur.execute("SELECT ReservePrice FROM VEHICLE WHERE VehicleID = %s", (auction["VehicleID"],))
    reserve = cur.fetchone()["ReservePrice"]
    if top is None:
        result, final = "No Qualifying Bid", None
    elif reserve is not None and top["BidAmount"] < reserve:
        cur.execute("UPDATE BID SET BidStatus = 'Reserve Not Met' WHERE BidID = %s", (top["BidID"],))
        result, final = "No Qualifying Bid", None
    else:
        cur.execute("UPDATE BID SET BidStatus = 'Won' WHERE BidID = %s", (top["BidID"],))
        result, final = "Sold", top["BidAmount"]
    cur.execute("UPDATE AUCTION SET AuctionStatus = %s, FinalPrice = %s WHERE AuctionID = %s",
                (result, final, auction_id))
    log.info("AUCTION_CLOSED auction=%s result=%s final=%s", auction_id, result, final)
    return {"AuctionID": auction_id, "result": result, "final_price": final,
            "winner_bid": top if result == "Sold" else None, "top_bid": top}


# ---- The closing job and sync-on-load (build step 9, docs/04 section 7.2) ---------

from app.db import get_db  # noqa: E402

_JOB_LOCK = "used_car_auction_close_job"


def activate_due(conn=None):
    """Step a: Scheduled auctions whose open time has passed become Active
    (the "System, at OpenDateTime" change). One statement, safe to repeat."""
    conn = conn or get_db()
    with conn.cursor() as cur:
        return cur.execute("""UPDATE AUCTION SET AuctionStatus = 'Active'
                              WHERE AuctionStatus = 'Scheduled' AND OpenDateTime <= UTC_TIMESTAMP(6)""")


def _close_one(conn, auction_id):
    """Steps b to d for one auction, in its own transaction. Returns the outcome,
    or None when another run (or a bid) already closed it."""
    conn.begin()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT *, UTC_TIMESTAMP(6) AS now FROM AUCTION WHERE AuctionID = %s FOR UPDATE",
                        (auction_id,))
            auction = cur.fetchone()
            # Re-check under the lock: a second copy of the job waits here, then skips.
            if not auction or auction["AuctionStatus"] != "Active" or auction["CloseDateTime"] > auction["now"]:
                conn.rollback()
                return None
            outcome = close_locked_auction(cur, auction, auction["now"])
        conn.commit()
        return outcome
    except BaseException:
        conn.rollback()
        raise


def run_close_job(conn=None, use_global_lock=True):
    """5.1 to 5.3 for every expired auction. Safe if two copies run at once:
    each auction row is locked and re-checked, so it closes exactly once and
    its emails go out once. GET_LOCK also lets an overlapping run skip early,
    but correctness never depends on it."""
    conn = conn or get_db()
    if use_global_lock:
        with conn.cursor() as cur:
            cur.execute("SELECT GET_LOCK(%s, 0) AS got", (_JOB_LOCK,))
            if not cur.fetchone()["got"]:
                log.info("CLOSE_JOB skipped: another run is in progress")
                return []
    try:
        activated = activate_due(conn)
        with conn.cursor() as cur:
            cur.execute("""SELECT AuctionID FROM AUCTION
                           WHERE AuctionStatus = 'Active' AND CloseDateTime <= UTC_TIMESTAMP(6)""")
            due = [r["AuctionID"] for r in cur.fetchall()]
        outcomes = [o for o in (_close_one(conn, a) for a in due) if o]
        log.info("CLOSE_JOB ran: activated=%s closed=%s", activated, len(outcomes))
    finally:
        if use_global_lock:
            with conn.cursor() as cur:
                cur.execute("SELECT RELEASE_LOCK(%s)", (_JOB_LOCK,))
    after_close(outcomes)
    return outcomes


def sync_auction(auction_id, conn=None):
    """Bring one auction up to date before it is shown (sync-on-load): activate
    it if its open time has passed, close it if its close time has passed.
    Costs one indexed read when nothing needs to change."""
    conn = conn or get_db()
    with conn.cursor() as cur:
        cur.execute("""SELECT AuctionStatus, OpenDateTime <= UTC_TIMESTAMP(6) AS opened,
                              CloseDateTime <= UTC_TIMESTAMP(6) AS expired
                       FROM AUCTION WHERE AuctionID = %s""", (auction_id,))
        row = cur.fetchone()
    if not row:
        return None
    if row["AuctionStatus"] == "Scheduled" and row["opened"]:
        with conn.cursor() as cur:
            cur.execute("""UPDATE AUCTION SET AuctionStatus = 'Active'
                           WHERE AuctionID = %s AND AuctionStatus = 'Scheduled'""", (auction_id,))
        row["AuctionStatus"] = "Active"
    if row["AuctionStatus"] == "Active" and row["expired"]:
        outcome = _close_one(conn, auction_id)
        if outcome:
            after_close([outcome])
        return outcome
    return None


def after_close(outcomes):
    """5.3 Notify Auction Winner, after the commit. Build step 10 sends the
    winning notice and the closing summary from here."""
    if not outcomes:
        return
    try:
        from app.services import notifications
    except ImportError:
        return
    for outcome in outcomes:
        try:
            notifications.auction_closed(outcome)
        except Exception:  # an email failure never undoes a close
            log.exception("EMAIL_FAILED auction=%s", outcome["AuctionID"])


# ---- 5.3 Closing Summary page (UR-10, docs/04 6.6) ---------------------------------------

CLOSED_STATUSES = ("Closed", "Sold", "No Qualifying Bid")


def closing_summary(auction_id):
    """The Closing Summary: the auction, its vehicle, the result and the buyer
    (the Won or Second Chance bid), or the reason nobody won. None if the
    auction doesn't exist."""
    from datetime import timedelta

    from app.db import query_one

    a = query_one(
        """SELECT a.*, v.VIN, v.ModelYear, v.Make, v.Model, v.ReservePrice,
                  (SELECT COUNT(*) FROM BID b WHERE b.AuctionID = a.AuctionID) AS BidCount
           FROM AUCTION a JOIN VEHICLE v ON v.VehicleID = a.VehicleID WHERE a.AuctionID = %s""",
        (auction_id,))
    if not a:
        return None
    buyer = query_one(
        """SELECT b.BidID, b.BidAmount, b.BidStatus, b.BidDateTime, b.BidSource,
                  c.CustomerID, c.FirstName, c.LastName, c.EmailAddress, c.PhoneNumber
           FROM BID b JOIN CUSTOMER c ON c.CustomerID = b.CustomerID
           WHERE b.AuctionID = %s AND b.BidStatus IN ('Won', 'Second Chance')
           ORDER BY b.BidAmount DESC LIMIT 1""", (auction_id,))
    top = query_one("""SELECT BidAmount, BidStatus FROM BID WHERE AuctionID = %s
                       ORDER BY BidAmount DESC, BidDateTime ASC, BidID ASC LIMIT 1""", (auction_id,))
    hours = query_one("SELECT SettingValue FROM SYSTEM_SETTING WHERE SettingName = 'SecondChanceHours'")
    hours = int(hours["SettingValue"]) if hours and hours["SettingValue"].isdigit() else 48
    deadline = None
    if buyer and buyer["BidStatus"] == "Won" and a["ClosedAt"]:
        deadline = a["ClosedAt"] + timedelta(hours=hours)
    declined = query_one("SELECT COUNT(*) AS n FROM BID WHERE AuctionID = %s AND BidStatus = 'Declined'",
                         (auction_id,))["n"]
    return {"a": a, "buyer": buyer, "top": top, "hours": hours, "deadline": deadline, "declined": declined,
            "closed": a["AuctionStatus"] in CLOSED_STATUSES}
