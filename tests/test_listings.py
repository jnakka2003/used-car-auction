"""Process 3.0: listing create/edit/cancel (T-30 to T-33), search (3.3) and detail (3.4)."""

from datetime import datetime, timedelta, timezone

import pytest

from app.services.timeutil import utc_to_et_input
from conftest import fetch_one, run_sql


def text(r):
    return r.get_data(as_text=True)


def et_in(**delta):
    """A datetime-local value (ET) that far from now."""
    return utc_to_et_input(datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(**delta))


def listing(vehicle_id=12, **changes):
    data = {"VehicleID": str(vehicle_id), "StartingPrice": "15000", "MinBidIncrement": "",
            "OpenDateTime": et_in(days=1), "CloseDateTime": et_in(days=3)}
    data.update(changes)
    return data


def approve(conn, vehicle_id=12):
    run_sql(conn, """UPDATE VEHICLE SET IsAuctionEligible = 1, BuyersGuideURL = 'https://example.com/g',
                     ApprovedByEmployeeID = 2, EligibilityApprovedAt = UTC_TIMESTAMP(6) WHERE VehicleID = %s""",
            (vehicle_id,))


# ---- T-30, T-31 Create ------------------------------------------------------------

def test_create_scheduled_listing_with_default_increment(as_staff, seeded):
    approve(seeded)
    response = as_staff.post("/staff/auctions/new", data=listing())
    assert response.status_code == 302
    row = fetch_one(seeded, "SELECT * FROM AUCTION WHERE VehicleID = 12")
    assert row["AuctionStatus"] == "Scheduled" and row["CreatedByEmployeeID"] == 3
    assert str(row["MinBidIncrement"]) == "100.00"                       # T-31 DefaultBidIncrement
    flash = text(as_staff.get("/staff/auctions"))
    assert f"Auction #{row['AuctionID']} saved for 2021 Honda Civic Sport. Status: Scheduled." in flash


def test_listing_that_opens_now_is_active(as_staff, seeded):
    approve(seeded)
    as_staff.post("/staff/auctions/new", data=listing(OpenDateTime=et_in(minutes=-5)))
    assert fetch_one(seeded, "SELECT AuctionStatus FROM AUCTION WHERE VehicleID = 12")["AuctionStatus"] == "Active"


@pytest.mark.parametrize("vehicle, changes, message", [
    (12, {}, "This vehicle isn&#39;t approved for auction."),
    (1, {}, "This vehicle already has a scheduled or active auction."),
    (11, {"StartingPrice": "0"}, "Starting price must be more than $0.00."),
    (11, {"MinBidIncrement": "0.50"}, "Minimum bid increment must be between $1.00 and $999,999.99."),
    (11, {"OpenDateTime": ""}, "Enter when bidding opens."),
    (11, {"CloseDateTime": et_in(hours=12)}, "Closing time must be after opening time."),
    (11, {"OpenDateTime": et_in(days=-3), "CloseDateTime": et_in(days=-1)}, "Closing time must be in the future."),
])
def test_listing_validation(as_staff, seeded, vehicle, changes, message):
    response = as_staff.post("/staff/auctions/new", data=listing(vehicle, **changes))
    assert response.status_code == 400 and message in text(response)


def test_form_lists_only_listable_vehicles(as_staff):
    html = text(as_staff.get("/staff/auctions/new"))
    assert "2017 Kia Sorento LX" in html          # eligible, its auction is Sold
    assert "2019 Honda Accord EX" not in html     # has an Active auction
    assert "2021 Honda Civic Sport" not in html   # not approved


# ---- T-32 Cancel ------------------------------------------------------------------

def test_cancel_scheduled(as_staff, seeded):
    assert "This can't be undone." in text(as_staff.get("/staff/auctions/5/cancel"))
    as_staff.post("/staff/auctions/5/cancel")
    assert fetch_one(seeded, "SELECT AuctionStatus FROM AUCTION WHERE AuctionID = 5")["AuctionStatus"] == "Cancelled"


def test_cancel_active_without_bids(as_staff, seeded):
    as_staff.post("/staff/auctions/3/cancel")
    assert fetch_one(seeded, "SELECT AuctionStatus FROM AUCTION WHERE AuctionID = 3")["AuctionStatus"] == "Cancelled"


def test_cannot_cancel_with_bids(as_staff, seeded):
    as_staff.post("/staff/auctions/1/cancel")
    assert "This auction already has bids and can&#39;t be cancelled." in text(as_staff.get("/staff/auctions"))
    assert fetch_one(seeded, "SELECT AuctionStatus FROM AUCTION WHERE AuctionID = 1")["AuctionStatus"] == "Active"


def test_cannot_cancel_sold(as_staff, seeded):
    as_staff.post("/staff/auctions/6/cancel")
    assert "Only scheduled or active auctions can be cancelled." in text(as_staff.get("/staff/auctions"))


# ---- T-33 Edit --------------------------------------------------------------------

def test_edit_scheduled(as_staff, seeded):
    page = text(as_staff.get("/staff/auctions/5/edit"))
    assert "Edit auction #5" in page and 'value="10000.00"' in page
    as_staff.post("/staff/auctions/5/edit", data=listing(5, StartingPrice="9500"))
    assert str(fetch_one(seeded, "SELECT StartingPrice FROM AUCTION WHERE AuctionID = 5")["StartingPrice"]) == "9500.00"


def test_cannot_edit_active(as_staff):
    response = as_staff.get("/staff/auctions/1/edit")
    assert response.status_code == 302
    assert "Only scheduled auctions can be edited." in text(as_staff.get("/staff/auctions"))


def test_cannot_edit_scheduled_that_has_opened(as_staff, seeded):
    run_sql(seeded, "UPDATE AUCTION SET OpenDateTime = UTC_TIMESTAMP(6) - INTERVAL 1 MINUTE WHERE AuctionID = 5")
    assert as_staff.get("/staff/auctions/5/edit").status_code == 302


# ---- 3.3 Search and 3.4 Detail ------------------------------------------------------

def test_search_lists_live_auctions(client, seeded):
    html = text(client.get("/auctions"))
    assert "4 auctions open now" in html and "2018 Nissan Rogue SV" in html   # Rogue under Opening soon


@pytest.mark.parametrize("query, present, absent", [
    ("make=Honda", "2019 Honda Accord EX", "Malibu"),
    ("model=raV", "RAV4", "2019 Honda Accord EX"),
    ("year_from=2019", "RAV4", "Malibu"),
    ("price_max=10000", "Malibu", "2019 Honda Accord EX"),
    ("mileage_max=50000", "2019 Honda Accord EX", "F-150"),
])
def test_search_filters(client, seeded, query, present, absent):
    html = text(client.get(f"/auctions?{query}"))
    assert present in html and absent not in html.split("Opening soon")[0]


@pytest.mark.parametrize("query, message", [
    ("year_from=2020&year_to=2019", "Year from must be the same as or earlier than Year to."),
    ("price_min=9000&price_max=100", "Minimum price must be less than maximum price."),
    ("mileage_max=lots", "Mileage must be a whole number from 0 to 999,999."),
])
def test_invalid_filters_are_explained_and_ignored(client, seeded, query, message):
    html = text(client.get(f"/auctions?{query}"))
    assert message in html and "4 auctions" in html


def test_detail_active(client, seeded):
    html = text(client.get("/auctions/1"))
    assert "2019 Honda Accord EX" in html and "$15,200.00" in html
    assert "Minimum next bid" in html and "$15,300.00" in html                # R5: 15,200 + 100
    assert "Read the FTC Buyers Guide" in html and "1HGCV1F36KA028415" in html
    assert "$15,000.00" not in html                                            # reserve never shown


def test_detail_first_bid_minimum_is_starting_price(client, seeded):
    assert "$20,000.00" in text(client.get("/auctions/3"))


def test_detail_sold_and_missing(client, seeded):
    assert "It sold for" in text(client.get("/auctions/6"))
    assert client.get("/auctions/999").status_code == 404


def test_home_cards_link_to_detail_now(client, seeded):
    assert 'href="/auctions/1"' in text(client.get("/"))
