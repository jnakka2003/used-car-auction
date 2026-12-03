"""Flask CLI commands (docs/04 sections 10 and 13).

    flask --app wsgi init-db [--seed] [--yes]
    flask --app wsgi set-demo-passwords
"""

import os

import click
from flask import current_app
from flask.cli import with_appcontext
from werkzeug.security import generate_password_hash

from app import db

DEMO_EMAIL_DOMAIN = "@demo.test"


def _database_label():
    settings = current_app.config["DATABASE"] or {}
    return f"{settings.get('database')} on {settings.get('host')}"


@click.command("init-db")
@click.option("--seed", is_flag=True, help="Also load the demo data from db/seed.sql.")
@click.option("--yes", is_flag=True, help="Don't ask for confirmation.")
@click.option("--create", is_flag=True, help="Create the database first if it doesn't exist (decision D-8).")
@with_appcontext
def init_db_command(seed, yes, create):
    """Drop and recreate every table from db/schema.sql."""
    label = _database_label()
    if not yes:
        click.confirm(
            f"This DELETES every table and row in {label}. Continue?", abort=True
        )
    settings = current_app.config["DATABASE"]
    if create:
        name = settings["database"]
        if not name.replace("_", "").isalnum():
            raise click.ClickException(f"Refusing to create a database named {name!r}.")
        server = db.connect(settings, database=False)
        try:
            with server.cursor() as cursor:
                cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{name}` "
                               "CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci")
        finally:
            server.close()
        click.echo(f"Database {name} is ready.")
    conn = db.connect(settings)
    try:
        count = db.run_sql_file(conn, "schema.sql")
        click.echo(f"Schema loaded into {label} ({count} statements).")
        if seed:
            count = db.run_sql_file(conn, "seed.sql")
            click.echo(f"Demo data loaded ({count} statements).")
            click.echo("Next: flask --app wsgi set-demo-passwords")
    finally:
        conn.close()


@click.command("set-demo-passwords")
@with_appcontext
def set_demo_passwords_command():
    """Hash DEMO_PASSWORD into every @demo.test account (decision D-6).

    The password itself never goes into the repo: it comes from the
    environment (.env locally, Railway variables in production).
    """
    password = os.environ.get("DEMO_PASSWORD", "")
    if len(password) < 10 or password == "choose-a-demo-password":
        raise click.ClickException(
            "Set DEMO_PASSWORD in .env to your own password, "
            "at least 10 characters (the same rule as registration)."
        )
    password_hash = generate_password_hash(password)
    pattern = "%" + DEMO_EMAIL_DOMAIN
    conn = db.connect(current_app.config["DATABASE"])
    try:
        with conn.cursor() as cursor:
            customers = cursor.execute(
                "UPDATE CUSTOMER SET PasswordHash = %s WHERE EmailAddress LIKE %s",
                (password_hash, pattern),
            )
            employees = cursor.execute(
                "UPDATE EMPLOYEE SET PasswordHash = %s WHERE WorkEmail LIKE %s",
                (password_hash, pattern),
            )
    finally:
        conn.close()
    click.echo(
        f"Demo password set on {customers} customer and {employees} employee "
        f"accounts in {_database_label()}."
    )


@click.command("run-close-job")
@with_appcontext
def run_close_job_command():
    """Activate due auctions and close expired ones now (5.1 to 5.3)."""
    from app.services.closing import run_close_job

    outcomes = run_close_job(conn=db.connect(current_app.config["DATABASE"]))
    for o in outcomes:
        click.echo(f"Auction #{o['AuctionID']}: {o['result']}" + (f" at ${o['final_price']:,.2f}" if o["final_price"] else ""))
    click.echo(f"{len(outcomes)} auction(s) closed.")


@click.command("send-test-email")
@click.argument("to", required=False)
@with_appcontext
def send_test_email_command(to):
    """Send one test email (to EMAIL_REDIRECT_TO, or the address given)."""
    from app.services.notifications import send_email

    to = to or current_app.config.get("EMAIL_REDIRECT_TO")
    if not to:
        raise click.ClickException("Give an address, or set EMAIL_REDIRECT_TO in .env.")
    backend = current_app.config.get("EMAIL_BACKEND")
    ok = send_email(to, "Used Car Auction test email", "test")
    click.echo(f"{'Sent' if ok else 'FAILED to send'} a test email with the {backend} backend.")
    if not ok:
        raise click.ClickException("See the EMAIL_FAILED line in the log above.")


def init_app(app):
    app.cli.add_command(backup_db_command)
    app.cli.add_command(send_test_email_command)
    app.cli.add_command(run_close_job_command)
    app.cli.add_command(init_db_command)
    app.cli.add_command(set_demo_passwords_command)


@click.command("backup-db")
@click.option("--out", default="dumps", help="Folder to write the backup into (git ignores dumps/).")
@with_appcontext
def backup_db_command(out):
    """Write every table's rows to a .sql file (the nightly backup, Q-6).

    Plain INSERT statements in foreign-key order, read through PyMySQL, so no
    MySQL client is needed. Restore: run db/schema.sql, then this file.
    """
    from datetime import datetime, timezone
    from pathlib import Path

    settings = current_app.config["DATABASE"]
    tables = ("EMPLOYEE", "CUSTOMER", "SYSTEM_SETTING", "VEHICLE", "AUCTION", "BID")
    folder = Path(out)
    folder.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    path = folder / f"{settings['database']}-{stamp}.sql"
    conn = db.connect(settings)
    total = 0
    try:
        with conn.cursor() as cursor, path.open("w", encoding="utf-8") as f:
            f.write(f"-- Backup of {settings['database']} taken {stamp} (UTC)\nSET FOREIGN_KEY_CHECKS = 0;\n")
            for table in tables:
                cursor.execute(f"SELECT * FROM {table}")
                rows = cursor.fetchall()
                total += len(rows)
                f.write(f"\n-- {table}: {len(rows)} rows\nDELETE FROM {table};\n")
                for row in rows:
                    columns = ", ".join(row)
                    values = ", ".join(_sql_literal(conn, v) for v in row.values())
                    f.write(f"INSERT INTO {table} ({columns}) VALUES ({values});\n")
            f.write("\nSET FOREIGN_KEY_CHECKS = 1;\n")
    finally:
        conn.close()
    click.echo(f"Backed up {total} rows from {_database_label()} to {path}.")


def _sql_literal(conn, value):
    if value is None:
        return "NULL"
    if isinstance(value, bool):  # BIT(1) columns come back as bools
        return "b'1'" if value else "b'0'"
    return conn.escape(value)
