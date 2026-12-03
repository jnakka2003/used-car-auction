"""The bid form and panel (UR-4, UR-5, form 5.4, motion in docs/04 7.5)."""

import pytest

from conftest import fetch_all, sign_in_as


def text(r):
    return r.get_data(as_text=True)


def test_anonymous_sees_log_in_to_bid(client, seeded):
    html = text(client.get("/auctions/1"))
    assert "Log in to bid" in html and 'name="BidAmount"' not in html
    assert client.post("/auctions/1/bid", data={"BidAmount": "20000"}).headers["Location"].startswith("/login")


def test_staff_cannot_bid_online(as_staff):
    assert "Staff accounts don&#39;t bid here." in text(as_staff.get("/auctions/1")) or \
           "Staff accounts don't bid here." in text(as_staff.get("/auctions/1"))
    assert as_staff.post("/auctions/1/bid", data={"BidAmount": "20000"}).status_code == 403


def test_leading_customer_sees_it(as_customer):
    html = text(as_customer.get("/auctions/1"))                  # Casey leads A1
    assert "You&#39;re the high bidder" in html and 'value="15300.00"' in html


def test_outbid_customer_sees_red_state(as_customer):
    html = text(as_customer.get("/auctions/4"))                  # Casey outbid on A4
    assert "You&#39;ve been outbid" in html and "bid-panel-outbid" in html
    assert 'value="6600.00"' in html                              # refilled with the new minimum


def test_accepted_bid_flashes_price_once(client, seeded):
    sign_in_as(client, "customer", 2)
    response = client.post("/auctions/1/bid", data={"BidAmount": "$15,300"})
    assert response.status_code == 302
    first = text(client.get("/auctions/1"))
    assert "Bid accepted. You&#39;re the high bidder at $15,300.00." in first and "flash-once" in first
    assert "flash-once" not in text(client.get("/auctions/1"))   # only once


def test_rejected_bid_shows_rule_and_minimum(as_customer, seeded):
    response = as_customer.post("/auctions/3/bid", data={"BidAmount": "100"})
    html = text(response)
    assert response.status_code == 409
    assert "Your bid must be at least $20,000.00." in html and "Minimum next bid: $20,000.00." not in html
    assert 'aria-invalid="true"' in html and 'value="100"' in html and 'id="BidAmount-error"' in html
    assert not fetch_all(seeded, "SELECT * FROM BID WHERE AuctionID = 3")


@pytest.mark.parametrize("amount, message", [
    ("", "Enter a bid amount."),
    ("0", "Enter an amount greater than $0."),
    ("-5", "Enter an amount greater than $0."),
    ("12.345", "Use dollars and cents only, like 12500 or 12500.00."),
    ("abc", "Use dollars and cents only, like 12500 or 12500.00."),
])
def test_t12_money_format(as_customer, amount, message):
    response = as_customer.post("/auctions/1/bid", data={"BidAmount": amount})
    assert response.status_code == 400 and message in text(response)


def test_countdown_colours(client, seeded):
    from conftest import run_sql
    run_sql(seeded, "UPDATE AUCTION SET CloseDateTime = UTC_TIMESTAMP(6) + INTERVAL 4 MINUTE WHERE AuctionID = 3")
    run_sql(seeded, "UPDATE AUCTION SET CloseDateTime = UTC_TIMESTAMP(6) + INTERVAL 30 MINUTE WHERE AuctionID = 4")
    assert 'text-danger" data-countdown' in text(client.get("/auctions/3"))    # red under 5 minutes
    assert 'text-warning" data-countdown' in text(client.get("/auctions/4"))   # amber under 1 hour
    assert 'text-muted" data-countdown' in text(client.get("/auctions/1"))     # steel otherwise


def test_phone_bid_bar(client, seeded):
    assert "bid-bar" in text(client.get("/auctions/1"))
    assert "bid-bar" not in text(client.get("/auctions/6"))
