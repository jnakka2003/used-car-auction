"""Process 4.0 Process Bids: T-01 to T-14, T-23a/b (docs/04 section 9).

Seed facts used here: A1 Active, high bid 15,200 by Casey (1), increment 100,
reserve 15,000. A3 Active, no bids, starting 20,000. A5 Scheduled (future).
A6 Sold, A8 No Qualifying Bid, A10 Cancelled. Customers 1-3 active, 4 inactive.
Employees: 1 admin, 2 manager, 3-4 staff.
"""

import random
import threading
from decimal import Decimal

import pytest

from app.db import connect
from app.services.bidding import place_bid
from app.services.timeutil import format_et
from conftest import fetch_all, fetch_one, run_sql


@pytest.fixture
def bid(app, seeded):
    """Call the service inside an app context: bid(auction, customer, amount, ...)."""
    def _bid(auction_id, customer_id, amount, **kw):
        with app.app_context():
            return place_bid(auction_id, customer_id, Decimal(str(amount)), **kw)
    return _bid


def auction(conn, auction_id):
    return fetch_one(conn, "SELECT * FROM AUCTION WHERE AuctionID = %s", (auction_id,))


def bids(conn, auction_id):
    return list(fetch_all(conn, "SELECT * FROM BID WHERE AuctionID = %s ORDER BY BidID", (auction_id,)))


# ---- R5 minimum next bid -----------------------------------------------------------

def test_t01_first_bid_below_starting_price(bid, seeded):
    r = bid(3, 2, "19999.99")
    assert not r.accepted and r["rule"] == "R5" and r["message"] == "Your bid must be at least $20,000.00."
    assert bids(seeded, 3) == [] and auction(seeded, 3)["CurrentHighBid"] is None


def test_t02_first_bid_at_starting_price(bid, seeded):
    r = bid(3, 2, "20000")
    assert r.accepted
    rows = bids(seeded, 3)
    assert len(rows) == 1 and rows[0]["BidStatus"] == "Leading" and rows[0]["BidSource"] == "Online"
    assert rows[0]["EnteredByEmployeeID"] is None
    assert auction(seeded, 3)["CurrentHighBid"] == Decimal("20000.00")


def test_t03_below_increment(bid, seeded):
    r = bid(1, 2, "15299.99")
    assert r["rule"] == "R5" and r["message"] == "Your bid must be at least $15,300.00."
    assert r["min_next"] == Decimal("15300.00") and len(bids(seeded, 1)) == 4


def test_t04_exactly_minimum_outbids_the_leader(bid, seeded):
    r = bid(1, 2, "15300")
    assert r.accepted and r["previous_leader"] == 1
    rows = bids(seeded, 1)
    assert [b["BidStatus"] for b in rows] == ["Outbid", "Outbid", "Outbid", "Outbid", "Leading"]
    assert auction(seeded, 1)["CurrentHighBid"] == Decimal("15300.00")


def test_raising_your_own_bid_notifies_no_one(bid, seeded):
    r = bid(1, 1, "15400")
    assert r.accepted and r["previous_leader"] is None


# ---- R4 after closing time (T-05, T-06) ----------------------------------------------

def test_t05_t06_bid_after_close_before_job(bid, seeded):
    run_sql(seeded, "UPDATE AUCTION SET CloseDateTime = UTC_TIMESTAMP(6) - INTERVAL 1 SECOND WHERE AuctionID = 1")
    close = auction(seeded, 1)["CloseDateTime"]
    r = bid(1, 2, "20000")
    assert r["rule"] == "R4" and r["message"] == f"Bidding closed at {format_et(close)}."
    assert len(bids(seeded, 1)) == 4                           # nothing stored
    a = auction(seeded, 1)
    assert a["AuctionStatus"] == "Sold" and a["FinalPrice"] == Decimal("15200.00")   # closed on bid
    assert bids(seeded, 1)[-1]["BidStatus"] == "Won"


# ---- R3 not open (T-07) -------------------------------------------------------------

@pytest.mark.parametrize("auction_id", [5, 6, 8, 10])
def test_t07_not_open(bid, auction_id):
    r = bid(auction_id, 2, "99999")
    assert r["rule"] == "R3" and r["message"] == "This auction is not open for bidding."


# ---- R1, R2 and the rule order (T-08 to T-11) ------------------------------------------

def test_t08_inactive_customer(bid):
    r = bid(1, 4, "99999", source="Walk-In", employee_id=3)
    assert r["rule"] == "R1" and r["message"] == "Your account can’t place bids right now. Please contact the dealership."


@pytest.mark.parametrize("employee_id, deactivate", [(4, True), (1, False), (None, False)])
def test_t09_walk_in_needs_active_staff(bid, seeded, employee_id, deactivate):
    if deactivate:
        run_sql(seeded, "UPDATE EMPLOYEE SET IsActive = 0 WHERE EmployeeID = %s", (employee_id,))
    r = bid(1, 3, "99999", source="Walk-In", employee_id=employee_id)
    assert r["rule"] == "R2" and r["message"] == "Walk-in bids must be entered by an active staff account."


def test_t10_first_failing_rule_wins(bid):
    r = bid(6, 4, "1", source="Walk-In", employee_id=1)        # R1, R2, R3 and R5 all fail
    assert r["rule"] == "R1"


def test_t11_walk_in_is_recorded_with_its_employee(bid, seeded):
    r = bid(1, 3, "15300", source="Walk-In", employee_id=3)
    assert r.accepted
    row = bids(seeded, 1)[-1]
    assert row["BidSource"] == "Walk-In" and row["EnteredByEmployeeID"] == 3 and row["CustomerID"] == 3


def test_online_bid_never_names_an_employee(bid, seeded):
    bid(1, 2, "15300", source="Online", employee_id=3)
    assert bids(seeded, 1)[-1]["EnteredByEmployeeID"] is None


# ---- Activate-on-bid (T-23a, T-23b) ---------------------------------------------------

def test_t23a_scheduled_past_open_accepts_the_bid(bid, seeded):
    run_sql(seeded, "UPDATE AUCTION SET OpenDateTime = UTC_TIMESTAMP(6) - INTERVAL 1 SECOND WHERE AuctionID = 5")
    r = bid(5, 2, "10000")
    assert r.accepted and auction(seeded, 5)["AuctionStatus"] == "Active"
    assert bids(seeded, 5)[0]["BidStatus"] == "Leading"


def test_t23b_scheduled_and_already_expired(bid, seeded):
    run_sql(seeded, """UPDATE AUCTION SET OpenDateTime = UTC_TIMESTAMP(6) - INTERVAL 2 DAY,
                       CloseDateTime = UTC_TIMESTAMP(6) - INTERVAL 1 DAY WHERE AuctionID = 5""")
    r = bid(5, 2, "10000")
    assert r["rule"] == "R4" and auction(seeded, 5)["AuctionStatus"] == "No Qualifying Bid"
    assert bids(seeded, 5) == []


# ---- Concurrency (T-13, T-14) ------------------------------------------------------------

def _race(app, db_settings, jobs):
    """Run place_bid for each (customer, amount) at the same moment, each thread
    on its own connection, as two browsers would."""
    barrier = threading.Barrier(len(jobs))
    results = [None] * len(jobs)

    def worker(i, customer_id, amount):
        conn = connect(db_settings)
        try:
            with app.app_context():
                barrier.wait()
                results[i] = place_bid(1, customer_id, Decimal(amount), conn=conn)
        finally:
            conn.close()

    threads = [threading.Thread(target=worker, args=(i, c, a)) for i, (c, a) in enumerate(jobs)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return results


def test_t13_two_equal_bids_at_once(app, seeded, db_settings):
    results = _race(app, db_settings, [(2, "15300"), (3, "15300")])
    accepted = [r for r in results if r.accepted]
    rejected = [r for r in results if not r.accepted]
    assert len(accepted) == 1 and len(rejected) == 1
    assert rejected[0]["rule"] == "R5" and rejected[0]["min_next"] == Decimal("15400.00")
    rows = bids(seeded, 1)
    assert sum(b["BidStatus"] == "Leading" for b in rows) == 1
    assert auction(seeded, 1)["CurrentHighBid"] == Decimal("15300.00")


def test_t14_twenty_bidders_at_once(app, seeded, db_settings):
    amounts = [str(15300 + 100 * i) for i in range(20)]
    random.shuffle(amounts)
    results = _race(app, db_settings, [(1 + i % 3, a) for i, a in enumerate(amounts)])
    accepted = [r for r in results if r.accepted]
    assert accepted, "at least one bid is accepted"
    rows = bids(seeded, 1)
    # Every stored bid beats the one before it by at least the increment (R5 held under load).
    for before, after in zip(rows, rows[1:]):
        assert after["BidAmount"] >= before["BidAmount"] + Decimal("100")
    assert sum(b["BidStatus"] == "Leading" for b in rows) == 1
    assert auction(seeded, 1)["CurrentHighBid"] == max(b["BidAmount"] for b in rows)
    assert len(rows) == 4 + len(accepted)                      # rejected bids are never stored
