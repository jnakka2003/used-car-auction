"""Status API (T-43), live polling hooks and My Bids (step 11, docs/04 7.4, 6.7)."""

from conftest import run_sql, sign_in_as


def text(r):
    return r.get_data(as_text=True)


def test_t43_status_api_for_the_leader(as_customer):
    data = as_customer.get("/api/auctions/1/status").get_json()   # Casey leads A1
    for key in ("status", "current_high_bid", "min_next_bid", "close_utc", "server_now_utc",
                "bid_count", "viewer_standing"):
        assert key in data
    assert data["status"] == "Active" and data["viewer_standing"] == "Leading"
    assert data["min_next_bid"] == "15300.00" and data["close_utc"].endswith("Z")


def test_status_api_anonymous_and_outbid(client, seeded):
    data = client.get("/api/auctions/3/status").get_json()        # A3: no bids
    assert data["viewer_standing"] is None and data["current_high_bid"] is None
    assert data["min_next_bid"] == "20000.00" and data["bid_count"] == 0
    sign_in_as(client, "customer", 1)
    assert client.get("/api/auctions/4/status").get_json()["viewer_standing"] == "Outbid"


def test_status_api_sees_another_bid(client, seeded):
    sign_in_as(client, "customer", 1)
    before = client.get("/api/auctions/1/status").get_json()
    sign_in_as(client, "customer", 2)  # Jordan outbids Casey through the bid route
    assert client.post("/auctions/1/bid", data={"BidAmount": before["min_next_bid"]}).status_code == 302
    sign_in_as(client, "customer", 1)
    after = client.get("/api/auctions/1/status").get_json()
    assert after["current_high_bid"] == before["min_next_bid"] and after["viewer_standing"] == "Outbid"
    assert after["bid_count"] == before["bid_count"] + 1


def test_status_api_closes_expired_auction(client, seeded):
    run_sql(seeded, "UPDATE AUCTION SET CloseDateTime = UTC_TIMESTAMP(6) - INTERVAL 1 SECOND WHERE AuctionID = 3")
    assert client.get("/api/auctions/3/status").get_json()["status"] == "No Qualifying Bid"


def test_status_api_404(client, seeded):
    assert client.get("/api/auctions/999/status").status_code == 404


def test_detail_page_has_live_hooks(client, seeded):
    html = text(client.get("/auctions/1"))
    assert "js/auction.js" in html and 'data-status-url="/api/auctions/1/status"' in html
    assert 'role="status"' in html and 'data-close-utc="' in html


def test_my_bids_lists_each_auction_once(as_customer):
    html = text(as_customer.get("/account/bids"))
    assert "My bids" in html and "You&#39;re the high bidder" in html and "Outbid" in html
    assert html.count('href="/auctions/1"') == 1 and "You won" in html   # Casey won A6


def test_my_bids_empty_and_login_required(client, seeded):
    assert client.get("/account/bids").headers["Location"].startswith("/login")
    new_id = run_sql(seeded, """INSERT INTO CUSTOMER (FirstName, LastName, EmailAddress, PhoneNumber, PasswordHash,
                                TermsAcceptedAt, RegistrationChannel) VALUES ('New', 'Bidder', 'new@demo.test',
                                '6035550199', 'x', UTC_TIMESTAMP(6), 'Online')""")
    sign_in_as(client, "customer", new_id)
    assert "You haven&#39;t bid yet." in text(client.get("/account/bids"))


def test_my_bids_staff_forbidden(as_staff):
    assert as_staff.get("/account/bids").status_code == 403
