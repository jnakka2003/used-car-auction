"""Database access with PyMySQL (docs/04 sections 1 and 3).

* One connection per request, stored on flask.g and closed at teardown.
* Every connection runs SET time_zone = '+00:00', so CURRENT_TIMESTAMP(6)
  and UTC_TIMESTAMP(6) agree and every stored time is UTC.
* Connections run in autocommit mode. Anything that changes more than one
  row, or must lock a row, uses the transaction() context manager.
* BIT(1) columns come back as Python bools.
"""

import re
from contextlib import contextmanager
from pathlib import Path

import pymysql
from flask import current_app, g
from pymysql.constants import FIELD_TYPE
from pymysql.converters import conversions as _default_conversions

DB_DIR = Path(__file__).resolve().parent.parent / "db"


def _bit_to_bool(value):
    """BIT(1) arrives as bytes, e.g. b'\\x01'. Turn it into True/False."""
    if isinstance(value, (bytes, bytearray)):
        return any(value)
    return bool(int(value))


_conversions = dict(_default_conversions)
_conversions[FIELD_TYPE.BIT] = _bit_to_bool


def connect(settings, database=True):
    """Open a new connection from a settings dict (see config.database_settings).

    database=False connects to the server without choosing a database,
    which is needed to CREATE DATABASE.
    """
    if not settings:
        raise RuntimeError(
            "No database is configured. Set DATABASE_URL in .env "
            "(see .env.example)."
        )
    args = dict(settings)
    if not database:
        args.pop("database", None)
    return pymysql.connect(
        **args,
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True,
        init_command="SET time_zone = '+00:00'",
        conv=_conversions,
        connect_timeout=10,
    )


def get_db():
    """The current request's connection, opened on first use."""
    if "db" not in g:
        g.db = connect(current_app.config["DATABASE"])
    return g.db


def close_db(exc=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


@contextmanager
def transaction(conn=None):
    """Run a block in one database transaction and yield a cursor.

    Commits if the block finishes, rolls back if it raises. Row locks taken
    with SELECT ... FOR UPDATE inside the block are held until then.
    """
    conn = conn or get_db()
    conn.begin()
    try:
        with conn.cursor() as cursor:
            yield cursor
        conn.commit()
    except BaseException:
        conn.rollback()
        raise


def query_one(sql, params=None, conn=None):
    with (conn or get_db()).cursor() as cursor:
        cursor.execute(sql, params)
        return cursor.fetchone()


def query_all(sql, params=None, conn=None):
    with (conn or get_db()).cursor() as cursor:
        cursor.execute(sql, params)
        return cursor.fetchall()


def execute(sql, params=None, conn=None):
    """Run one statement in autocommit mode. Returns the last insert id."""
    with (conn or get_db()).cursor() as cursor:
        cursor.execute(sql, params)
        return cursor.lastrowid


_COMMENT = re.compile(r"(^|\s)--[^\n]*")


def split_sql(text):
    """Split a .sql file into statements.

    Our .sql files are simple: no stored procedures, no DELIMITER, no ';'
    or '--' inside string values. Comments are dropped.
    """
    text = _COMMENT.sub(r"\1", text)
    return [stmt.strip() for stmt in text.split(";") if stmt.strip()]


def run_sql_file(conn, filename):
    """Run every statement in db/<filename> on the given connection."""
    statements = split_sql((DB_DIR / filename).read_text(encoding="utf-8"))
    with conn.cursor() as cursor:
        for statement in statements:
            cursor.execute(statement)
    return len(statements)


def init_app(app):
    app.teardown_appcontext(close_db)
