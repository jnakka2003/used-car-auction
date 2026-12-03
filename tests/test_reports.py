"""Management reports 6.1 to 6.4 (T-41, UR-12, docs/04 section 6)."""

from decimal import Decimal

from conftest import fetch_all, run_sql


def text(r):
    return r.get_data(as_text=True)


def four_sold(conn):
    """T-41's known data: 4 Sold (A6, A7, A11, and A9 turned Sold at 4,500), 1 NQB (A8), 1 Cancelled (A10)."""
    run_sql(conn, "UPDATE AUCTION SET AuctionStatus = 'Sold', FinalPrice = 4500 WHERE AuctionID = 9")


def test_t41_sell_through_and_days_to_sale(app, seeded):
    four_sold(seeded)
    from app.services import reports
    with app.test_request_context():
        start, end, _ = reports.parse_range({})
        overall, months = reports.performance(start, end)
    assert overall["rate"] == Decimal("0.8") and overall["met"]            # 4 / (4 + 1); cancelled left out
    rows = fetch_all(seeded, """SELECT a.ClosedAt, v.DateAcquired FROM AUCTION a JOIN VEHICLE v ON v.VehicleID = a.VehicleID
                               WHERE a.AuctionStatus = 'Sold'""")
    by_hand = sum((r["ClosedAt"].date() - r["DateAcquired"]).days for r in rows) / Decimal(len(rows))
    assert overall["avg_days"] == by_hand
    assert sum(m["closed"] for m in months) == 5


def test_t41_completed_differences(app, seeded):
    four_sold(seeded)
    from app.services import reports
    with app.test_request_context():
        start, end, _ = reports.parse_range({})
        rows, totals = reports.completed_auctions(start, end)
    assert totals["count"] == 5 and totals["sold"] == 4 and totals["total_final"] == Decimal("49900.00")
    by_hand = (Decimal(3400) / 14000 + Decimal(2600) / 12000 + Decimal(2400) / 11000 + Decimal(500) / 4000) * 100 / 4
    assert abs(totals["avg_pct"] - by_hand) < Decimal("0.0001")
    a6 = next(r for r in rows if r["AuctionID"] == 6)
    assert a6["Difference"] == Decimal("3400.00") and a6["FirstName"] == "Casey"


def test_report_pages_render(as_manager, seeded):
    four_sold(seeded)
    html = text(as_manager.get("/manager/reports/performance"))
    assert "80%" in html and "Meets the 60% target" in html and "Generated " in html and "by Morgan Diaz" in html
    html = text(as_manager.get("/manager/reports/completed"))
    assert "$49,900.00" in html and "+20.1%" in html and "Casey Carter" in html
    html = text(as_manager.get("/manager/reports/active"))
    assert "2019 Honda Accord EX" in html and "2018 Nissan Rogue SV" in html and "Reserve met?" in html
    assert "Reports" in text(as_manager.get("/manager/reports"))


def test_aging_report(as_manager, seeded):
    html = text(as_manager.get("/manager/reports/aging"))
    assert "2016 Ford Escape SE" in html            # 70 days, not eligible
    assert "2021 Honda Civic Sport" not in html     # 12 days
    assert "2015 Jeep Wrangler" not in html         # sold at auction
    assert "(60+)" in html
    eligible = text(as_manager.get("/manager/reports/aging?eligible=1&min_days=0"))
    assert "2016 Ford Escape SE" not in eligible and "2019 Honda Accord" in eligible
    bad = text(as_manager.get("/manager/reports/aging?min_days=abc"))
    assert "Minimum days on lot must be a whole number from 0 to 9999." in bad


def test_date_range_errors_and_empty_state(as_manager):
    html = text(as_manager.get("/manager/reports/completed?start=2026-12-01&end=2026-01-01"))
    assert "The start date must be on or before the end date." in html
    html = text(as_manager.get("/manager/reports/completed?start=2020-01-01&end=2020-01-31"))
    assert "No auction closed in this date range." in html
    assert "Enter a date like 2026-12-01." in text(as_manager.get("/manager/reports/performance?start=12/01/2026"))


def test_reports_are_manager_only(as_staff):
    assert as_staff.get("/manager/reports").status_code == 403
    assert as_staff.get("/manager/reports/aging").status_code == 403
