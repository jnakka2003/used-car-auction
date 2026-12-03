"""Process 5.0 Close Auctions: T-16 to T-24 (docs/04 section 9).

Seed: A1 Active (high 15,200 by Casey, reserve 15,000), A2 Active closing in
10 minutes (high 18,500 by Jordan, reserve 18,000), A3 Active no bids,
A4 Active (high 6,500, reserve 7,500), A5 Scheduled (no reserve change).
"""

import threading
from decimal import Decimal

import pytest

from app.db import connect
from app.services import closing
from conftest import fetch_all, fetch_one, run_sql


def expire(conn, *auction_ids):
    for a in auction_ids:
        run_sql(conn, "UPDATE AUCTION SET CloseDateTime = UTC_TIMESTAMP(6) - INTERVAL 1 SECOND WHERE AuctionID = %s", (a,))


def auction(conn, a):
    return fetch_one(conn, "SELECT * FROM AUCTION WHERE AuctionID = %s", (a,))


def top_bid(conn, a):
    return fetch_one(conn, "SELECT * FROM BID WHERE AuctionID = %s ORDER BY BidAmount DESC LIMIT 1", (a,))


@pytest.fixture
def job(app, seeded, db_settings):
    def _run(**kw):
        conn = connect(db_settings)
        try:
            with app.app_context():
                return closing.run_close_job(conn=conn, **kw)
        finally:
            conn.close()
    return _run


def test_t16_reserve_met_sold(job, seeded):
    expire(seeded, 1)
    outcomes = job()
    assert [o["AuctionID"] for o in outcomes] == [1]
    a = auction(seeded, 1)
    assert a["AuctionStatus"] == "Sold" and a["FinalPrice"] == Decimal("15200.00") and a["ClosedAt"]
    assert top_bid(seeded, 1)["BidStatus"] == "Won"


def test_t17_reserve_not_met(job, seeded):
    expire(seeded, 4)
    job()
    a = auction(seeded, 4)
    assert a["AuctionStatus"] == "No Qualifying Bid" and a["FinalPrice"] is None and a["ClosedAt"]
    assert top_bid(seeded, 4)["BidStatus"] == "Reserve Not Met"


def test_t18_no_bids(job, seeded):
    expire(seeded, 3)
    job()
    a = auction(seeded, 3)
    assert a["AuctionStatus"] == "No Qualifying Bid" and a["ClosedAt"] is not None


def test_t19_no_reserve_any_bid_wins(job, seeded):
    run_sql(seeded, "UPDATE VEHICLE SET ReservePrice = NULL WHERE VehicleID = 4")
    expire(seeded, 4)
    job()
    assert auction(seeded, 4)["AuctionStatus"] == "Sold"


def test_t20_tie_goes_to_the_earlier_bid(job, seeded):
    run_sql(seeded, """INSERT INTO BID (AuctionID, CustomerID, BidAmount, BidDateTime, BidSource, BidStatus) VALUES
                       (3, 2, 21000, UTC_TIMESTAMP(6) - INTERVAL 2 HOUR, 'Online', 'Outbid'),
                       (3, 3, 21000, UTC_TIMESTAMP(6) - INTERVAL 1 HOUR, 'Online', 'Leading')""")
    run_sql(seeded, "UPDATE AUCTION SET CurrentHighBid = 21000 WHERE AuctionID = 3")
    expire(seeded, 3)
    job()
    won = fetch_one(seeded, "SELECT CustomerID FROM BID WHERE AuctionID = 3 AND BidStatus = 'Won'")
    assert won["CustomerID"] == 2


@pytest.mark.parametrize("global_lock", [True, False])
def test_t21_two_jobs_at_once_close_each_auction_once(app, seeded, db_settings, global_lock):
    expire(seeded, 1, 3, 4)
    barrier = threading.Barrier(2)
    results = []

    def worker():
        conn = connect(db_settings)
        try:
            with app.app_context():
                barrier.wait()
                results.append(closing.run_close_job(conn=conn, use_global_lock=global_lock))
        finally:
            conn.close()

    threads = [threading.Thread(target=worker) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    closed = [o["AuctionID"] for run in results for o in run]
    assert sorted(closed) == [1, 3, 4]                      # each closed exactly once
    assert auction(seeded, 1)["AuctionStatus"] == "Sold"
    assert len(fetch_all(seeded, "SELECT * FROM BID WHERE AuctionID = 1 AND BidStatus = 'Won'")) == 1


def test_t22_job_leaves_others_alone(job, seeded):
    job()
    assert auction(seeded, 1)["AuctionStatus"] == "Active"
    assert auction(seeded, 5)["AuctionStatus"] == "Scheduled"


def test_t23_job_activates_due_scheduled(job, seeded):
    run_sql(seeded, "UPDATE AUCTION SET OpenDateTime = UTC_TIMESTAMP(6) - INTERVAL 1 SECOND WHERE AuctionID = 5")
    job()
    assert auction(seeded, 5)["AuctionStatus"] == "Active"


def test_t23c_activate_on_load(client, seeded):
    run_sql(seeded, "UPDATE AUCTION SET OpenDateTime = UTC_TIMESTAMP(6) - INTERVAL 1 SECOND WHERE AuctionID = 5")
    html = client.get("/auctions/5").get_data(as_text=True)
    assert auction(seeded, 5)["AuctionStatus"] == "Active" and "Starting bid" in html
    run_sql(seeded, "UPDATE AUCTION SET AuctionStatus = 'Scheduled' WHERE AuctionID = 5")
    client.get("/auctions")
    assert auction(seeded, 5)["AuctionStatus"] == "Active"


def test_t24_close_on_load(client, seeded):
    expire(seeded, 1)
    html = client.get("/auctions/1").get_data(as_text=True)
    assert "It sold for" in html and "$15,200.00" in html
    assert auction(seeded, 1)["AuctionStatus"] == "Sold"


def test_close_on_bid_then_page_shows_result(as_customer, seeded):
    expire(seeded, 4)
    response = as_customer.post("/auctions/4/bid", data={"BidAmount": "9000"})
    assert response.status_code == 409 and "Bidding closed at" in response.get_data(as_text=True)
    assert auction(seeded, 4)["AuctionStatus"] == "No Qualifying Bid"


def test_scheduler_never_starts_in_tests(app):
    from app import scheduler
    assert app.testing and scheduler._started is False


def test_cli_run_close_job(app, seeded):
    expire(seeded, 1)
    result = app.test_cli_runner().invoke(args=["run-close-job"])
    assert "Auction #1: Sold at $15,200.00" in result.output
