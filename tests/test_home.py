"""Homepage: featured auctions come live from the database (process 3.3)."""

from app.db import run_sql_file
from app.templating import time_left


def run(conn, sql):
    with conn.cursor() as cursor:
        cursor.execute(sql)


def home_html(client):
    response = client.get("/")
    assert response.status_code == 200
    return response.get_data(as_text=True)


def test_home_shows_live_seeded_auctions_only(client, conn):
    run_sql_file(conn, "seed.sql")
    html = home_html(client)
    # Live (Active, close in the future): A1 Accord, A2 F-150, A3 RAV4, A4 Malibu
    for vehicle in ("2019 Honda Accord EX", "2017 Ford F-150 XLT", "2020 Toyota RAV4 LE",
                    "2016 Chevrolet Malibu LT"):
        assert vehicle in html
    # Sold, No Qualifying Bid and Cancelled auctions never appear
    for vehicle in ("Jeep", "Subaru", "BMW", "Mazda", "Hyundai", "Kia"):
        assert vehicle not in html
    # Scheduled A5 appears under "Opening soon", not as live
    assert "upcoming-title" in html and "2018 Nissan Rogue SV" in html
    assert "4 auctions open for bidding" in html


def test_home_shows_real_prices_and_bid_counts(client, conn):
    run_sql_file(conn, "seed.sql")
    html = home_html(client)
    assert "$15,200.00" in html and "4 bids" in html      # A1: current high bid
    assert "$20,000.00" in html and "No bids yet" in html  # A3: starting price, no bids


def test_ending_next_is_the_soonest_live_auction(client, conn):
    run_sql_file(conn, "seed.sql")
    html = home_html(client)
    spotlight = html.split("Ending next", 1)[1].split("</h2>", 1)[0]
    assert "2017 Ford F-150 XLT" in spotlight             # A2 closes in 10 minutes
    assert "Ending soon" in html                           # under-1-hour badge


def test_expired_active_auction_is_not_live(client, conn):
    """Close time passed but the closing job hasn't run: not shown as live."""
    run_sql_file(conn, "seed.sql")
    run(conn, "UPDATE AUCTION SET CloseDateTime = UTC_TIMESTAMP(6) - INTERVAL 1 MINUTE WHERE AuctionID = 2")
    assert "F-150" not in home_html(client)


def test_scheduled_auction_past_open_time_is_live(client, conn):
    """Activate-on-load rule: open time passed, job not run yet -> shown as live."""
    run_sql_file(conn, "seed.sql")
    run(conn, "UPDATE AUCTION SET OpenDateTime = UTC_TIMESTAMP(6) - INTERVAL 1 MINUTE WHERE AuctionID = 5")
    html = home_html(client)
    assert "5 auctions open for bidding" in html
    assert "upcoming-title" not in html                   # no "Opening soon" section


def test_empty_state_when_nothing_is_live(client, conn):
    html = home_html(client)
    assert "No auctions open right now" in html
    assert "No auctions are open for bidding right now." in html


def test_home_has_no_reserve_prices(client, conn):
    """Reserve prices are for staff only (docs/04 section 5.7)."""
    run_sql_file(conn, "seed.sql")
    html = home_html(client)
    assert "$15,000.00" not in html and "Reserve" not in html


def test_time_left_format():
    assert time_left(2 * 86400 + 4 * 3600 + 59) == "2d 4h"
    assert time_left(3 * 3600 + 12 * 60) == "3h 12m"
    assert time_left(42 * 60 + 5) == "42m 05s"
    assert time_left(0) == "Bidding closed"
