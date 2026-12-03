"""Walk-in bids (T-11, UR-8), customer lookup, bid history (UR-9), closing
summary (UR-10) and the staff dashboard (build step 12)."""

from conftest import fetch_all, fetch_one, run_sql, sign_in_as

NO_MATCH = "No registered customer matches that email or phone. Ask the customer to register at the kiosk first."


def text(r):
    return r.get_data(as_text=True)


def test_dashboard_is_staff_landing(as_staff):
    html = text(as_staff.get("/staff"))
    assert "Closing today" in html and "Needs closing summary" in html and "Second chance pending" in html
    assert "2017 Ford F-150" in html                     # A2 closes 10 minutes after seeding


def test_customer_lookup_by_email_and_phone(as_staff):
    assert "Riley Patel" in text(as_staff.get("/staff/customers?q=KIOSK@demo.test"))
    assert "Riley Patel" in text(as_staff.get("/staff/customers?q=(603) 555-0113"))
    html = text(as_staff.get("/staff/customers?q=nobody@demo.test"))
    assert NO_MATCH in html and 'aria-invalid="true"' in html


def test_walk_in_lookup_no_match(as_staff):
    assert NO_MATCH in text(as_staff.get("/staff/auctions/3/walk-in-bid?q=6035559999"))


def test_t11_walk_in_bid_saved_correctly(as_staff, seeded):
    page = text(as_staff.get("/staff/auctions/3/walk-in-bid?q=kiosk@demo.test"))
    assert "Riley Patel" in page and 'value="20000.00"' in page
    response = as_staff.post("/staff/auctions/3/walk-in-bid",
                             data={"customer": "3", "BidAmount": "20000", "Confirm": "1"})
    assert response.status_code == 302 and response.headers["Location"] == "/staff/auctions/3/bids"
    bid = fetch_one(seeded, "SELECT * FROM BID WHERE AuctionID = 3")
    assert bid["BidSource"] == "Walk-In" and bid["EnteredByEmployeeID"] == 3 and bid["CustomerID"] == 3
    html = text(as_staff.get("/staff/auctions/3/bids"))
    assert "Walk-in bid of $20,000.00 accepted for Riley Patel. Entered by Sam Rivera." in html
    assert "Walk-In" in html


def test_walk_in_needs_confirmation(as_staff, seeded):
    response = as_staff.post("/staff/auctions/3/walk-in-bid", data={"customer": "3", "BidAmount": "20000"})
    assert response.status_code == 400 and "Confirm that the customer asked for this bid." in text(response)
    assert not fetch_all(seeded, "SELECT * FROM BID WHERE AuctionID = 3")


def test_walk_in_r1_inactive_customer(as_staff, seeded):
    response = as_staff.post("/staff/auctions/3/walk-in-bid", data={"customer": "4", "BidAmount": "20000", "Confirm": "1"})
    assert "Your account can’t place bids right now. Please contact the dealership." in text(response)
    assert not fetch_all(seeded, "SELECT * FROM BID WHERE AuctionID = 3")


def test_walk_in_r5_and_money_check(as_staff):
    low = as_staff.post("/staff/auctions/3/walk-in-bid", data={"customer": "3", "BidAmount": "100", "Confirm": "1"})
    assert "Your bid must be at least $20,000.00." in text(low)
    bad = as_staff.post("/staff/auctions/3/walk-in-bid", data={"customer": "3", "BidAmount": "abc", "Confirm": "1"})
    assert "Use dollars and cents only, like 12500 or 12500.00." in text(bad)


def test_walk_in_outbid_sends_email(app, as_staff):
    app.config.update(EMAIL_BACKEND="memory", EMAIL_REDIRECT_TO="")
    as_staff.post("/staff/auctions/1/walk-in-bid", data={"customer": "3", "BidAmount": "15300", "Confirm": "1"})
    sent = app.extensions.get("outbox", [])
    assert [m["to"] for m in sent if m["template"] == "outbid"] == [["customer@demo.test"]]


def test_customer_cannot_use_walk_in(as_customer):
    assert as_customer.get("/staff/auctions/3/walk-in-bid").status_code == 403
    assert as_customer.get("/staff/customers").status_code == 403


def test_bid_history_ranked(as_staff):
    html = text(as_staff.get("/staff/auctions/6/bids"))
    order = [html.index(x) for x in ("$17,400.00", "$16,800.00", "$16,200.00", "$15,000.00")]
    assert order == sorted(order) and "Casey Carter" in html and "Sam Rivera" in html


def test_bid_history_live_refresh_hook(as_staff):
    assert 'data-refresh-url="/api/auctions/1/status"' in text(as_staff.get("/staff/auctions/1/bids"))
    assert "data-refresh-url" not in text(as_staff.get("/staff/auctions/6/bids"))


def test_closing_summary_sold(as_staff):
    html = text(as_staff.get("/staff/auctions/6/summary"))
    assert "Winner" in html and "Casey Carter" in html and "customer@demo.test" in html and "$17,400.00" in html
    assert "48 hours after closing" in html


def test_closing_summary_reserve_not_met_and_no_bids(as_staff):
    assert "No bid met the reserve. The top bid was" in text(as_staff.get("/staff/auctions/8/summary"))
    assert "No bids were placed." in text(as_staff.get("/staff/auctions/9/summary"))
    assert "hasn&#39;t closed yet" in text(as_staff.get("/staff/auctions/1/summary"))


def test_closing_summary_closes_expired_on_load(as_staff, seeded):
    run_sql(seeded, "UPDATE AUCTION SET CloseDateTime = UTC_TIMESTAMP(6) - INTERVAL 1 SECOND WHERE AuctionID = 2")
    html = text(as_staff.get("/staff/auctions/2/summary"))
    assert "Jordan Lee" in html and "$18,500.00" in html


def test_staff_login_lands_on_dashboard(client, seeded):
    from werkzeug.security import generate_password_hash
    run_sql(seeded, "UPDATE EMPLOYEE SET PasswordHash = %s WHERE EmployeeID = 3", (generate_password_hash("staff-pass-123"),))
    response = client.post("/staff/login", data={"email": "staff@demo.test", "password": "staff-pass-123"})
    assert response.headers["Location"] == "/staff"
