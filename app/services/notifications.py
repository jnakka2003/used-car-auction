"""Email notices (UR-6, docs/04 section 6.8): 4.4 Notify Outbid Bidder and
5.3 Notify Auction Winner (the winning notice and the closing summary).

Backends (EMAIL_BACKEND): "console" prints the email to the log (local
development), "resend" sends it through Resend, "memory" keeps it in a list
(tests). EMAIL_REDIRECT_TO (decision D-2) sends every email to one inbox
instead, with the real recipient shown in the subject and the first line.
Emails go out after the database commit, and a failure is logged as
EMAIL_FAILED: it never undoes a bid or a close.
"""

import logging
import os

from flask import current_app, render_template

from app.db import query_all, query_one
from app.services.timeutil import format_et

log = logging.getLogger("app.notifications")


def site_url():
    """Links in emails: SITE_URL, else Railway's own public domain, else local."""
    if os.environ.get("SITE_URL"):
        return os.environ["SITE_URL"].rstrip("/")
    if os.environ.get("RAILWAY_PUBLIC_DOMAIN"):
        return "https://" + os.environ["RAILWAY_PUBLIC_DOMAIN"]
    return "http://localhost:5000"


def outbox():
    """The memory backend's sent emails (tests)."""
    return current_app.extensions.setdefault("outbox", [])


def send_email(to, subject, template, **context):
    """Render email/<template>.txt and .html and send them. Returns True if sent."""
    cfg = current_app.config
    context.setdefault("site_url", site_url())
    context.setdefault("dealership_phone", cfg.get("DEALERSHIP_PHONE") or "the dealership")
    text = render_template(f"email/{template}.txt", **context)
    html = render_template(f"email/{template}.html", **context)
    recipients = [to] if isinstance(to, str) else list(to)
    redirect_to = (cfg.get("EMAIL_REDIRECT_TO") or "").strip()
    if redirect_to:
        subject = f"{subject} [to: {', '.join(recipients)}]"
        note = f"Originally addressed to: {', '.join(recipients)}\n\n"
        text, html = note + text, f"<p><em>{note.strip()}</em></p>" + html
        recipients = [redirect_to]
    backend = cfg.get("EMAIL_BACKEND", "console")
    try:
        if backend == "memory":
            outbox().append({"to": recipients, "subject": subject, "text": text, "html": html, "template": template})
        elif backend == "resend":
            import resend

            resend.api_key = cfg["RESEND_API_KEY"]
            resend.Emails.send({"from": cfg.get("EMAIL_FROM") or "Used Car Auction <onboarding@resend.dev>",
                                "to": recipients, "subject": subject, "text": text, "html": html})
        else:
            log.info("EMAIL (console) to=%s subject=%s\n%s", recipients, subject, text)
    except Exception:
        log.exception("EMAIL_FAILED template=%s to=%s", template, recipients)
        return False
    log.info("EMAIL_SENT template=%s backend=%s", template, backend)
    return True


def _auction_facts(auction_id):
    return query_one(
        """SELECT a.*, v.ModelYear, v.Make, v.Model, v.VIN,
                  CONCAT(v.ModelYear, ' ', v.Make, ' ', v.Model) AS Vehicle,
                  TIMESTAMPDIFF(SECOND, UTC_TIMESTAMP(6), a.CloseDateTime) AS SecondsLeft
           FROM AUCTION a JOIN VEHICLE v ON v.VehicleID = a.VehicleID WHERE a.AuctionID = %s""",
        (auction_id,))


def _customer(customer_id):
    return query_one("SELECT CustomerID, FirstName, LastName, EmailAddress, PhoneNumber FROM CUSTOMER WHERE CustomerID = %s",
                     (customer_id,))


# ---- 4.4 Notify Outbid Bidder ------------------------------------------------------

def outbid(customer_id, auction_id):
    """Outbid Notice: FirstName, the auction, the new high bid, the minimum next bid."""
    customer, auction = _customer(customer_id), _auction_facts(auction_id)
    if not customer or not auction:
        return False
    from app.templating import time_left

    return send_email(customer["EmailAddress"], f"You've been outbid on the {auction['Vehicle']}", "outbid",
                      customer=customer, a=auction, time_left=time_left(auction["SecondsLeft"]),
                      min_next=auction["CurrentHighBid"] + auction["MinBidIncrement"])


# ---- 5.3 Notify Auction Winner ----------------------------------------------------------

def _closing_summary_recipients(auction):
    """The staff member who created the listing, plus every active Sales Manager (Q-9)."""
    rows = query_all("""SELECT WorkEmail FROM EMPLOYEE WHERE IsActive = 1
                        AND (EmployeeID = %s OR RoleCode = 'Sales Manager')""", (auction["CreatedByEmployeeID"],))
    return sorted({r["WorkEmail"] for r in rows})


def auction_closed(outcome, second_chance=False):
    """After a close (or a second chance offer): the Winning Notice to the winner
    and the Closing Summary to staff. Called after the commit."""
    auction = _auction_facts(outcome["AuctionID"])
    winner = None
    if outcome.get("winner_bid"):
        winner = _customer(outcome["winner_bid"]["CustomerID"])
        hours = query_one("SELECT SettingValue FROM SYSTEM_SETTING WHERE SettingName = 'SecondChanceHours'")
        subject = (f"Second chance offer: {auction['Vehicle']}" if second_chance
                   else f"You won the {auction['Vehicle']}!")
        send_email(winner["EmailAddress"], subject, "winning", customer=winner, a=auction,
                   second_chance=second_chance, hours=hours["SettingValue"] if hours else "48")
    result = "Sold at ${:,.2f}".format(auction["FinalPrice"]) if auction["AuctionStatus"] == "Sold" else "No Qualifying Bid"
    send_email(_closing_summary_recipients(auction), f"Auction #{auction['AuctionID']} closed: {result}",
               "closing_summary", a=auction, winner=winner, outcome=outcome, second_chance=second_chance,
               closed_at=format_et(auction["ClosedAt"]))
