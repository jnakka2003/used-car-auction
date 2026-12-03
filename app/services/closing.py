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
