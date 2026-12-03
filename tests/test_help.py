"""Online help, bidder terms and the inline help links on forms (build step 16)."""

import pytest


def text(r):
    return r.get_data(as_text=True)


@pytest.mark.parametrize("path, words", [
    ("/help", "For bidders"),
    ("/help/bidding", "minimum next bid"),
    ("/help/staff", "Enter a walk-in bid"),
    ("/terms", "48 hours"),
])
def test_help_pages_are_public(client, seeded, path, words):
    response = client.get(path)
    assert response.status_code == 200 and words in text(response)


def test_terms_follow_second_chance_setting(client, seeded):
    from conftest import run_sql
    run_sql(seeded, "UPDATE SYSTEM_SETTING SET SettingValue = '72' WHERE SettingName = 'SecondChanceHours'")
    assert "72 hours" in text(client.get("/terms"))


def test_help_in_navigation(client, seeded):
    assert 'href="/help"' in text(client.get("/auctions"))


@pytest.mark.parametrize("role, path, anchor", [
    (None, "/register", "/help/bidding#register"),
    (None, "/auctions/1", "/help/bidding#bid"),
    ("staff", "/staff/vehicles/new", "/help/staff#vehicles"),
    ("staff", "/staff/auctions/new", "/help/staff#listings"),
    ("staff", "/staff/auctions/3/walk-in-bid", "/help/staff#walk-in"),
    ("manager", "/manager/vehicles/12/eligibility", "/help/staff#vehicles"),
    ("manager", "/manager/auctions/6/second-chance", "/help/staff#closing"),
    ("manager", "/manager/reports", "/help/staff#reports"),
    ("admin", "/admin/employees/new", "/help/staff#admin"),
    ("admin", "/admin/settings", "/help/staff#admin"),
])
def test_every_form_links_to_its_help(client, seeded, role, path, anchor):
    from conftest import sign_in_as
    ids = {"staff": 3, "manager": 2, "admin": 1}
    if role:
        sign_in_as(client, "employee", ids[role])
    assert f'href="{anchor}"' in text(client.get(path))
