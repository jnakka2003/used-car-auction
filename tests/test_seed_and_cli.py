"""The demo seed data is consistent, and the database CLI commands work."""

import re
from decimal import Decimal

import pytest
from werkzeug.security import check_password_hash

from app.db import run_sql_file, split_sql

VIN = re.compile(r"^[A-HJ-NPR-Z0-9]{17}$")  # 17 characters, no I, O or Q


@pytest.fixture
def seeded(conn):
    run_sql_file(conn, "seed.sql")
    return conn


def rows(conn, sql, params=None):
    with conn.cursor() as cursor:
        cursor.execute(sql, params)
        return cursor.fetchall()


def test_split_sql_drops_comments():
    text = "-- header; with semicolon\nSELECT 1; -- trailing\nSELECT @now - INTERVAL 1 DAY;\n"
    assert split_sql(text) == ["SELECT 1", "SELECT @now - INTERVAL 1 DAY"]


def test_one_login_per_role(seeded):
    roles = rows(seeded, "SELECT RoleCode, COUNT(*) AS n FROM EMPLOYEE GROUP BY RoleCode")
    counts = {row["RoleCode"]: row["n"] for row in roles}
    assert counts == {"Administrator": 1, "Sales Manager": 1, "Sales Staff": 2}
    customers = rows(seeded, "SELECT EmailAddress, IsActive, RegistrationChannel FROM CUSTOMER")
    assert len(customers) == 4
    assert any(not c["IsActive"] for c in customers)          # demo of rule R1
    assert any(c["RegistrationChannel"] == "Kiosk" for c in customers)


def test_seed_passwords_are_unusable_until_set(seeded):
    hashes = rows(seeded, "SELECT PasswordHash FROM CUSTOMER UNION ALL SELECT PasswordHash FROM EMPLOYEE")
    assert all(not check_password_hash(h["PasswordHash"], "anything") for h in hashes)


def test_vins_are_valid(seeded):
    vins = [r["VIN"] for r in rows(seeded, "SELECT VIN FROM VEHICLE")]
    assert len(vins) == 13
    assert all(VIN.match(v) for v in vins), vins


def test_every_auction_status_except_closed(seeded):
    statuses = {r["AuctionStatus"] for r in rows(seeded, "SELECT AuctionStatus FROM AUCTION")}
    # Closed only lasts inside the closing transaction, so it is never seeded.
    assert statuses == {"Active", "Scheduled", "Sold", "No Qualifying Bid", "Cancelled"}


def test_high_bids_and_final_prices_match_the_bids(seeded):
    auctions = rows(seeded, "SELECT * FROM AUCTION")
    for a in auctions:
        bids = rows(seeded, "SELECT * FROM BID WHERE AuctionID = %s ORDER BY BidDateTime", (a["AuctionID"],))
        top = max((b["BidAmount"] for b in bids), default=None)
        assert a["CurrentHighBid"] == top, a["AuctionID"]

        statuses = [b["BidStatus"] for b in bids]
        if a["AuctionStatus"] == "Active" and bids:
            assert statuses.count("Leading") == 1
            assert bids[-1]["BidStatus"] == "Leading"
        if a["AuctionStatus"] == "Sold":
            won = [b for b in bids if b["BidStatus"] == "Won"]
            assert len(won) == 1 and won[0]["BidAmount"] == a["FinalPrice"] == top

        # Rule R5: each bid beats the previous one by at least the increment.
        previous = None
        for b in bids:
            minimum = a["StartingPrice"] if previous is None else previous + a["MinBidIncrement"]
            assert b["BidAmount"] >= minimum, (a["AuctionID"], b["BidID"])
            assert a["OpenDateTime"] <= b["BidDateTime"] <= a["CloseDateTime"]
            previous = b["BidAmount"]


def test_sell_through_is_sixty_percent(seeded):
    result = rows(seeded, """
        SELECT SUM(AuctionStatus = 'Sold') AS sold,
               SUM(AuctionStatus IN ('Sold', 'No Qualifying Bid')) AS finished
        FROM AUCTION""")[0]
    assert Decimal(result["sold"]) / Decimal(result["finished"]) == Decimal("0.6")


def test_init_db_command_rebuilds_and_seeds(app, conn):
    result = app.test_cli_runner().invoke(args=["init-db", "--seed", "--yes"])
    assert result.exit_code == 0, result.output
    assert rows(conn, "SELECT COUNT(*) AS n FROM AUCTION")[0]["n"] == 11


def test_set_demo_passwords(app, seeded, monkeypatch):
    monkeypatch.setenv("DEMO_PASSWORD", "demo-password-123")
    result = app.test_cli_runner().invoke(args=["set-demo-passwords"])
    assert result.exit_code == 0, result.output
    assert "4 customer and 4 employee" in result.output
    row = rows(seeded, "SELECT PasswordHash FROM EMPLOYEE WHERE WorkEmail = 'admin@demo.test'")[0]
    assert check_password_hash(row["PasswordHash"], "demo-password-123")


def test_set_demo_passwords_requires_a_real_password(app, monkeypatch):
    monkeypatch.setenv("DEMO_PASSWORD", "choose-a-demo-password")
    result = app.test_cli_runner().invoke(args=["set-demo-passwords"])
    assert result.exit_code != 0
