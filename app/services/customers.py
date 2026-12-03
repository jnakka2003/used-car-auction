"""Process 1.0 Register Customer (docs/02 section 1.2, UR-1).

Registration Data -> check the email isn't already registered (Existing
Customer Email) -> save the New Customer Record -> Registration Confirmation.
"""

import pymysql
from werkzeug.security import generate_password_hash

from app.db import execute, query_one

CHANNELS = {"online": "Online", "kiosk": "Kiosk"}


class EmailAlreadyRegistered(Exception):
    """The email belongs to an existing customer (D1 is unique on EmailAddress)."""


def email_registered(email):
    return query_one("SELECT 1 AS found FROM CUSTOMER WHERE EmailAddress = %s", (email,)) is not None


def register_customer(first_name, last_name, email, phone, password, channel="online"):
    """Save a new customer and return the Registration Confirmation fields.

    TermsAcceptedAt is the server's UTC time: the form only reaches here when
    the bidder terms box was ticked. The password is stored only as a salted
    hash (werkzeug scrypt).
    """
    if email_registered(email):
        raise EmailAlreadyRegistered(email)
    try:
        customer_id = execute(
            """INSERT INTO CUSTOMER (FirstName, LastName, EmailAddress, PhoneNumber,
                                     PasswordHash, TermsAcceptedAt, RegistrationChannel)
               VALUES (%s, %s, %s, %s, %s, UTC_TIMESTAMP(6), %s)""",
            (first_name, last_name, email, phone, generate_password_hash(password),
             CHANNELS.get(channel, "Online")),
        )
    except pymysql.err.IntegrityError as error:
        # Two registrations with the same email at the same moment: the unique
        # key rejects the second one.
        if error.args and error.args[0] == 1062:
            raise EmailAlreadyRegistered(email) from error
        raise
    return {"CustomerID": customer_id, "FirstName": first_name, "EmailAddress": email}
