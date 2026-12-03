"""T-34: every CHECK constraint in the data dictionary rejects bad rows.

Rows are inserted straight into MySQL, bypassing the application, to prove
the database itself enforces each rule (docs/02 section 3.0).
"""

import pymysql
import pytest

CHECK_VIOLATION = 3819  # MySQL ER_CHECK_CONSTRAINT_VIOLATED


def insert(conn, table, **values):
    columns = ", ".join(values)
    placeholders = ", ".join(["%s"] * len(values))
    with conn.cursor() as cursor:
        cursor.execute(
            f"INSERT INTO {table} ({columns}) VALUES ({placeholders})",
            tuple(values.values()),
        )
        return cursor.lastrowid


def employee(conn, **overrides):
    values = dict(
        FirstName="Sam", LastName="Rivera", WorkEmail="sam@example.test",
        RoleCode="Sales Staff", PasswordHash="x",
    )
    values.update(overrides)
    return insert(conn, "EMPLOYEE", **values)


def customer(conn, **overrides):
    values = dict(
        FirstName="Casey", LastName="Carter", EmailAddress="casey@example.test",
        PhoneNumber="6035550111", PasswordHash="x",
        TermsAcceptedAt="2026-12-01 12:00:00", RegistrationChannel="Online",
    )
    values.update(overrides)
    return insert(conn, "CUSTOMER", **values)


def vehicle(conn, approver_id, **overrides):
    values = dict(
        VIN="1HGCV1F36KA028415", Make="Honda", Model="Accord", ModelYear=2019,
        Mileage=48200, ConditionGrade="Good", DateAcquired="2026-09-01",
        AskingPrice=18995, BuyersGuideURL="https://example.com/guide",
        IsAuctionEligible=1, ReservePrice=15000,
        ApprovedByEmployeeID=approver_id, EligibilityApprovedAt="2026-10-01 12:00:00",
    )
    values.update(overrides)
    return insert(conn, "VEHICLE", **values)


def auction(conn, vehicle_id, creator_id, **overrides):
    values = dict(
        VehicleID=vehicle_id, CreatedByEmployeeID=creator_id, StartingPrice=14000,
        MinBidIncrement=100, OpenDateTime="2026-12-01 12:00:00",
        CloseDateTime="2026-12-05 12:00:00", AuctionStatus="Active",
    )
    values.update(overrides)
    return insert(conn, "AUCTION", **values)


@pytest.fixture
def base(conn):
    """One employee, customer, eligible vehicle and active auction."""
    emp = employee(conn)
    cust = customer(conn)
    veh = vehicle(conn, emp)
    auc = auction(conn, veh, emp)
    return {"conn": conn, "employee": emp, "customer": cust, "vehicle": veh, "auction": auc}


def assert_check_fails(func, constraint):
    with pytest.raises(pymysql.err.OperationalError) as error:
        func()
    code, message = error.value.args
    assert code == CHECK_VIOLATION
    assert constraint in message


def test_valid_rows_are_accepted(base):
    conn = base["conn"]
    insert(conn, "BID", AuctionID=base["auction"], CustomerID=base["customer"],
           BidAmount=14000, BidSource="Online", BidStatus="Leading")
    insert(conn, "BID", AuctionID=base["auction"], CustomerID=base["customer"],
           EnteredByEmployeeID=base["employee"], BidAmount=14100,
           BidSource="Walk-In", BidStatus="Leading")
    insert(conn, "SYSTEM_SETTING", SettingName="DefaultBidIncrement",
           SettingValue="100.00", UpdatedByEmployeeID=base["employee"])


# --- EMPLOYEE and CUSTOMER -------------------------------------------------

def test_employee_role_domain(conn):
    assert_check_fails(lambda: employee(conn, RoleCode="Cashier"), "ck_employee_role")


def test_customer_channel_domain(conn):
    assert_check_fails(
        lambda: customer(conn, RegistrationChannel="Phone"), "ck_customer_channel"
    )


# --- VEHICLE ----------------------------------------------------------------

@pytest.mark.parametrize(
    "overrides, constraint",
    [
        ({"ModelYear": 1979}, "ck_vehicle_model_year"),
        ({"Mileage": -1}, "ck_vehicle_mileage"),
        ({"Mileage": 1000000}, "ck_vehicle_mileage"),
        ({"ConditionGrade": "Great"}, "ck_vehicle_condition"),
        ({"AskingPrice": -1}, "ck_vehicle_asking_price"),
        ({"ReservePrice": -1}, "ck_vehicle_reserve_price"),
        ({"BuyersGuideURL": None}, "ck_vehicle_eligibility"),
        ({"ApprovedByEmployeeID": None}, "ck_vehicle_eligibility"),
        ({"EligibilityApprovedAt": None}, "ck_vehicle_eligibility"),
    ],
)
def test_vehicle_checks(conn, overrides, constraint):
    emp = employee(conn)
    assert_check_fails(lambda: vehicle(conn, emp, **overrides), constraint)


def test_vehicle_not_eligible_needs_no_approval(conn):
    vehicle(conn, None, IsAuctionEligible=0, BuyersGuideURL=None,
            EligibilityApprovedAt=None, ReservePrice=None)


# --- AUCTION ----------------------------------------------------------------

@pytest.mark.parametrize(
    "overrides, constraint",
    [
        ({"StartingPrice": 0}, "ck_auction_starting_price"),
        ({"MinBidIncrement": 0}, "ck_auction_increment"),
        ({"CloseDateTime": "2026-12-01 12:00:00"}, "ck_auction_close_after_open"),
        ({"AuctionStatus": "Pending"}, "ck_auction_status"),
        ({"AuctionStatus": "Sold", "ClosedAt": "2026-12-05 12:00:01"},
         "ck_auction_final_price"),
        ({"AuctionStatus": "No Qualifying Bid", "FinalPrice": 15000,
          "ClosedAt": "2026-12-05 12:00:01"}, "ck_auction_final_price"),
        ({"AuctionStatus": "Closed"}, "ck_auction_closed_at"),
        ({"AuctionStatus": "Sold", "FinalPrice": 15000}, "ck_auction_closed_at"),
    ],
)
def test_auction_checks(conn, overrides, constraint):
    emp = employee(conn)
    veh = vehicle(conn, emp)
    assert_check_fails(lambda: auction(conn, veh, emp, **overrides), constraint)


def test_sold_auction_with_final_price_and_closed_at_is_accepted(conn):
    emp = employee(conn)
    veh = vehicle(conn, emp)
    auction(conn, veh, emp, AuctionStatus="Sold", FinalPrice=15000,
            CurrentHighBid=15000, ClosedAt="2026-12-05 12:00:01")


# --- BID --------------------------------------------------------------------

@pytest.mark.parametrize(
    "overrides, constraint",
    [
        ({"BidAmount": 0}, "ck_bid_amount"),
        ({"BidSource": "Phone"}, "ck_bid_source"),
        ({"BidStatus": "Winning"}, "ck_bid_status"),
        ({"BidSource": "Walk-In"}, "ck_bid_source_employee"),
        ({"BidSource": "Online", "EnteredByEmployeeID": "EMPLOYEE"}, "ck_bid_source_employee"),
    ],
)
def test_bid_checks(base, overrides, constraint):
    values = dict(AuctionID=base["auction"], CustomerID=base["customer"],
                  BidAmount=14000, BidSource="Online", BidStatus="Leading")
    values.update(overrides)
    if values.get("EnteredByEmployeeID") == "EMPLOYEE":
        values["EnteredByEmployeeID"] = base["employee"]
    assert_check_fails(lambda: insert(base["conn"], "BID", **values), constraint)


# --- Session settings and conversions --------------------------------------

def test_connection_uses_utc(conn):
    with conn.cursor() as cursor:
        cursor.execute("SELECT @@session.time_zone AS tz")
        assert cursor.fetchone()["tz"] == "+00:00"


def test_bit_columns_come_back_as_bool(conn):
    employee(conn)
    employee(conn, WorkEmail="off@example.test", IsActive=0)
    with conn.cursor() as cursor:
        cursor.execute("SELECT IsActive FROM EMPLOYEE ORDER BY EmployeeID")
        assert [row["IsActive"] for row in cursor.fetchall()] == [True, False]
