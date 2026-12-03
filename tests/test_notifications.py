"""T-15 and the closing emails (UR-6, docs/04 section 6.8), memory backend."""

import pytest

from app import create_app
from app.services import closing, notifications
from conftest import run_sql, sign_in_as


@pytest.fixture
def mail_app(db_settings):
    return create_app({"TESTING": True, "SECRET_KEY": "x", "DATABASE": db_settings, "WTF_CSRF_ENABLED": False,
                       "SESSION_COOKIE_SECURE": False, "EMAIL_BACKEND": "memory", "EMAIL_REDIRECT_TO": "",
                       "DEALERSHIP_PHONE": "6035550100"})


def sent(app):
    return app.extensions.get("outbox", [])


def test_t15_outbid_email_goes_to_the_previous_leader_only(mail_app, seeded):
    client = mail_app.test_client()
    sign_in_as(client, "customer", 2)                       # Jordan outbids Casey on A1
    client.post("/auctions/1/bid", data={"BidAmount": "15300"})
    mails = sent(mail_app)
    assert len(mails) == 1 and mails[0]["to"] == ["customer@demo.test"]
    assert mails[0]["subject"] == "You've been outbid on the 2019 Honda Accord EX"
    assert "New high bid: $15,300.00" in mails[0]["text"] and "at least: $15,400.00" in mails[0]["text"]
    client.post("/auctions/1/bid", data={"BidAmount": "15500"})   # Jordan raises own bid: no email
    assert len(sent(mail_app)) == 1


def test_winning_notice_and_closing_summary(mail_app, seeded):
    run_sql(seeded, "UPDATE AUCTION SET CloseDateTime = UTC_TIMESTAMP(6) - INTERVAL 1 SECOND WHERE AuctionID = 1")
    with mail_app.app_context():
        closing.run_close_job()
    mails = sent(mail_app)
    winning = [m for m in mails if m["template"] == "winning"]
    summary = [m for m in mails if m["template"] == "closing_summary"]
    assert winning[0]["to"] == ["customer@demo.test"] and winning[0]["subject"] == "You won the 2019 Honda Accord EX!"
    assert "Final price: $15,200.00" in winning[0]["text"] and "within 48 hours" in winning[0]["text"]
    # Q-9: the creator (staff, EmployeeID 3) and every active Sales Manager.
    assert summary[0]["to"] == ["manager@demo.test", "staff@demo.test"]
    assert "Winner: Casey Carter" in summary[0]["text"] and "6035550111" in summary[0]["text"]


def test_no_qualifying_bid_summary(mail_app, seeded):
    run_sql(seeded, "UPDATE AUCTION SET CloseDateTime = UTC_TIMESTAMP(6) - INTERVAL 1 SECOND WHERE AuctionID = 4")
    with mail_app.app_context():
        closing.run_close_job()
    mails = sent(mail_app)
    assert [m["template"] for m in mails] == ["closing_summary"]
    assert mails[0]["subject"] == "Auction #4 closed: No Qualifying Bid"
    assert "No bid met the reserve. Top bid: $6,500.00." in mails[0]["text"]


def test_redirect_puts_real_recipient_in_subject(mail_app, seeded):
    mail_app.config["EMAIL_REDIRECT_TO"] = "inbox@example.test"
    with mail_app.app_context():
        notifications.outbid(1, 1)
    mail = sent(mail_app)[0]
    assert mail["to"] == ["inbox@example.test"]
    assert mail["subject"].endswith("[to: customer@demo.test]")
    assert mail["text"].startswith("Originally addressed to: customer@demo.test")


def test_email_failure_never_undoes_the_bid(mail_app, seeded, monkeypatch):
    mail_app.config["EMAIL_BACKEND"] = "resend"
    mail_app.config["RESEND_API_KEY"] = ""
    client = mail_app.test_client()
    sign_in_as(client, "customer", 2)
    response = client.post("/auctions/1/bid", data={"BidAmount": "15300"})
    assert response.status_code == 302                       # bid accepted despite the failed email


def test_send_test_email_cli(mail_app):
    result = mail_app.test_cli_runner().invoke(args=["send-test-email", "someone@example.test"])
    assert "Sent a test email with the memory backend." in result.output
