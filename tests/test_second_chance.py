"""5.4 Offer Second Chance (T-25 to T-29, UR-13, docs/04 7.3 and 5.9).

Seed A6 (V6, reserve 16,000): Casey Won at 17,400; Riley 16,800 (walk-in) and
15,000; Jordan 16,200.
"""

from conftest import fetch_one, run_sql


def text(r):
    return r.get_data(as_text=True)


def status_of(conn, bid_id):
    return fetch_one(conn, "SELECT BidStatus FROM BID WHERE BidID = %s", (bid_id,))["BidStatus"]


def auction(conn, auction_id=6):
    return fetch_one(conn, "SELECT AuctionStatus, FinalPrice FROM AUCTION WHERE AuctionID = %s", (auction_id,))


def offer(client, bid_id, auction_id=6):
    return client.post(f"/manager/auctions/{auction_id}/second-chance", data={"BidID": str(bid_id)})


def test_review_page_ranks_bidders(as_manager):
    html = text(as_manager.get("/manager/auctions/6/second-chance"))
    assert "Current winner" in html and "Casey Carter" in html
    order = [html.index(x) for x in ("Casey Carter", "Riley Patel", "Jordan Lee")]
    assert order == sorted(order) and "$15,000.00" not in html     # one row per customer (T-26)


def test_t25_next_eligible_skips_inactive_and_below_reserve(as_manager, seeded):
    # B inactive (Riley), C below reserve (Jordan), D eligible (a new bidder, Dana)
    run_sql(seeded, "UPDATE CUSTOMER SET IsActive = 0 WHERE CustomerID = 3")          # Riley inactive
    run_sql(seeded, "UPDATE BID SET BidAmount = 15500 WHERE BidID = 11")              # Jordan below reserve
    d = run_sql(seeded, """INSERT INTO CUSTOMER (FirstName, LastName, EmailAddress, PhoneNumber, PasswordHash,
                           TermsAcceptedAt, RegistrationChannel) VALUES ('Dana', 'Wells', 'dana@demo.test',
                           '6035550199', 'x', UTC_TIMESTAMP(6), 'Online')""")
    dana_bid = run_sql(seeded, """INSERT INTO BID (AuctionID, CustomerID, BidAmount, BidDateTime, BidSource, BidStatus)
                                  VALUES (6, %s, 16100, UTC_TIMESTAMP(6) - INTERVAL 8 DAY, 'Online', 'Outbid')""", (d,))
    response = offer(as_manager, 13)
    assert response.status_code == 302
    assert status_of(seeded, 13) == "Declined" and status_of(seeded, dana_bid) == "Second Chance"
    assert auction(seeded) == {"AuctionStatus": "Sold", "FinalPrice": 16100}
    html = text(as_manager.get("/manager/auctions/6/second-chance"))
    assert "Second chance offer sent to Dana Wells at $16,100.00. They have 48 hours to confirm with sales staff." in html


def test_t26_uses_each_customers_highest_bid(as_manager, seeded):
    offer(as_manager, 13)
    assert status_of(seeded, 12) == "Second Chance"      # Riley's 16,800, not her 15,000
    assert status_of(seeded, 10) == "Outbid"


def test_t27_skips_customer_who_declined_this_vehicle_before(as_manager, seeded):
    # Riley declined V6 in an earlier auction of the same vehicle.
    old = run_sql(seeded, """INSERT INTO AUCTION (VehicleID, CreatedByEmployeeID, StartingPrice, MinBidIncrement,
                             OpenDateTime, CloseDateTime, AuctionStatus, ClosedAt)
                             VALUES (6, 3, 1000, 100, UTC_TIMESTAMP(6) - INTERVAL 60 DAY, UTC_TIMESTAMP(6) - INTERVAL 50 DAY,
                                     'No Qualifying Bid', UTC_TIMESTAMP(6) - INTERVAL 50 DAY)""")
    run_sql(seeded, """INSERT INTO BID (AuctionID, CustomerID, BidAmount, BidDateTime, BidSource, BidStatus)
                       VALUES (%s, 3, 5000, UTC_TIMESTAMP(6) - INTERVAL 55 DAY, 'Online', 'Declined')""", (old,))
    offer(as_manager, 13)
    assert status_of(seeded, 12) == "Outbid" and status_of(seeded, 11) == "Second Chance"   # Jordan next


def test_t28_none_left_gives_no_qualifying_bid(app, as_manager, seeded):
    app.config.update(EMAIL_BACKEND="memory", EMAIL_REDIRECT_TO="")
    run_sql(seeded, "UPDATE CUSTOMER SET IsActive = 0 WHERE CustomerID IN (2, 3)")
    offer(as_manager, 13)
    assert auction(seeded) == {"AuctionStatus": "No Qualifying Bid", "FinalPrice": None}
    assert "No eligible bidder is left. Auction #6 is now No Qualifying Bid, and the vehicle can be listed again." \
        in text(as_manager.get("/manager/auctions/6/second-chance"))
    assert [m["template"] for m in app.extensions["outbox"]] == ["closing_summary"]


def test_offer_emails_second_chance_notice(app, as_manager, seeded):
    app.config.update(EMAIL_BACKEND="memory", EMAIL_REDIRECT_TO="")
    offer(as_manager, 13)
    sent = app.extensions["outbox"]
    assert sent[0]["subject"].startswith("Second chance offer: 2015 Jeep Wrangler")
    assert sent[0]["to"] == ["kiosk@demo.test"] and sent[1]["template"] == "closing_summary"


def test_t29_confirm_sale(as_manager, seeded):
    offer(as_manager, 13)
    response = as_manager.post("/manager/auctions/6/confirm-sale", data={"BidID": "12"})
    assert response.status_code == 302 and status_of(seeded, 12) == "Won"
    assert auction(seeded)["AuctionStatus"] == "Sold"
    assert "Sale confirmed. Riley Patel&#39;s bid is now Won." in text(as_manager.get("/manager/auctions/6/second-chance"))


def test_confirm_only_second_chance(as_manager, seeded):
    as_manager.post("/manager/auctions/6/confirm-sale", data={"BidID": "13"})
    assert "Only a second chance offer can be confirmed here." in text(as_manager.get("/manager/auctions/6/second-chance"))
    assert status_of(seeded, 13) == "Won"


def test_stale_and_not_sold_messages(as_manager, seeded):
    offer(as_manager, 13)
    offer(as_manager, 13)  # the page was out of date: bid 13 is no longer the buyer
    assert "This offer has already changed. Refresh the page." in text(as_manager.get("/manager/auctions/6/second-chance"))
    offer(as_manager, 17, auction_id=8)
    assert "This auction isn&#39;t sold, so a second chance offer can&#39;t be made." in \
        text(as_manager.get("/manager/auctions/8/second-chance"))


def test_staff_cannot_make_offers(as_staff, seeded):
    assert as_staff.get("/manager/auctions/6/second-chance").status_code == 403
    assert offer(as_staff, 13).status_code == 403
    assert status_of(seeded, 13) == "Won"
