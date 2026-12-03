"""T-42 time zone handling, display filters, and the shared layout."""

from datetime import date, datetime
from decimal import Decimal

from app.services.timeutil import (
    et_input_to_utc, format_date, format_et, parse_et_input, to_et, utc_to_et_input,
)
from app.templating import money, number


# --- T-42: UTC <-> Eastern Time ------------------------------------------

def test_format_et_standard_time():
    assert format_et(datetime(2026, 12, 2, 20, 15)) == "Dec 2, 2026 3:15 PM ET"


def test_format_et_daylight_time_and_seconds():
    assert format_et(datetime(2026, 7, 4, 4, 5, 9), seconds=True) == "Jul 4, 2026 12:05:09 AM ET"


def test_dst_fall_back_boundary():
    # 2026-11-01: clocks go from 2:00 AM EDT back to 1:00 AM EST (06:00 UTC).
    before = to_et(datetime(2026, 11, 1, 5, 30))
    after = to_et(datetime(2026, 11, 1, 6, 30))
    assert (before.hour, before.minute, before.tzname()) == (1, 30, "EDT")
    assert (after.hour, after.minute, after.tzname()) == (1, 30, "EST")


def test_et_input_round_trip():
    utc = datetime(2026, 12, 3, 14, 0)            # 9:00 AM EST
    assert utc_to_et_input(utc) == "2026-12-03T09:00"
    assert parse_et_input("2026-12-03T09:00") == utc


def test_et_input_in_summer_uses_daylight_offset():
    assert et_input_to_utc(datetime(2026, 7, 1, 9, 0)) == datetime(2026, 7, 1, 13, 0)


def test_parse_et_input_rejects_bad_values():
    assert parse_et_input("tomorrow") is None
    assert parse_et_input("") is None
    assert parse_et_input(None) is None


def test_format_date_and_blanks():
    assert format_date(date(2026, 9, 1)) == "Sep 1, 2026"
    assert format_et(None) == "" and format_date(None) == ""


# --- Money and number display -------------------------------------------

def test_money():
    assert money(Decimal("12500")) == "$12,500.00"
    assert money(9999.5) == "$9,999.50"
    assert money(Decimal("-25")) == "-$25.00"
    assert money(None) == "—"


def test_number():
    assert number(48200) == "48,200"
    assert number(None) == "—"


# --- Layout ----------------------------------------------------------------

def test_styleguide_renders_shared_components(client):
    html = client.get("/dev/styleguide").get_data(as_text=True)
    assert 'href="#main"' in html                       # skip link
    assert "/static/css/app.css" in html
    assert 'name="viewport"' in html
    assert 'role="alert"' in html                       # error flash stays until dismissed
    assert "badge-solid-danger" in html and "You&#39;ve been outbid" in html
    assert 'aria-invalid="true"' in html and 'aria-describedby="EmailAddress-error"' in html
    assert "$12,500.00" in html


def test_404_page(client):
    response = client.get("/no-such-page")
    assert response.status_code == 404
    assert "We couldn't find that page" in response.get_data(as_text=True)


def test_styleguide_is_not_registered_in_production(db_settings, monkeypatch):
    from app import create_app

    # Production runs without debug. (setenv, not delenv: create_app's
    # load_dotenv would otherwise restore FLASK_DEBUG=1 from .env.)
    monkeypatch.setenv("FLASK_DEBUG", "0")
    app = create_app({"SECRET_KEY": "x", "DATABASE": db_settings})
    assert not app.debug and not app.testing
    assert "dev.styleguide" not in app.view_functions
