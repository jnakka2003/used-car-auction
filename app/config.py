"""Application configuration, read from environment variables.

Locally the values come from a .env file (see .env.example); on Railway
they come from the service's Variables tab. Nothing secret is hard-coded.
"""

import os
from datetime import timedelta
from urllib.parse import unquote, urlparse


def _env_bool(name, default=False):
    value = os.environ.get(name)
    if value is None or value.strip() == "":
        return default
    return value.strip().lower() in ("1", "true", "yes", "on")


def parse_database_url(url):
    """Turn mysql://user:pass@host:port/dbname into PyMySQL connect() arguments."""
    parsed = urlparse(url)
    if parsed.scheme not in ("mysql", "mysql+pymysql"):
        raise ValueError("DATABASE_URL must start with mysql://")
    database = parsed.path.lstrip("/")
    if not parsed.hostname or not database:
        raise ValueError("DATABASE_URL must include a host and a database name")
    return {
        "host": parsed.hostname,
        "port": parsed.port or 3306,
        "user": unquote(parsed.username or ""),
        "password": unquote(parsed.password or ""),
        "database": database,
    }


def database_settings():
    """Read the database connection settings.

    DATABASE_URL wins. Otherwise Railway's MYSQLHOST / MYSQLPORT / MYSQLUSER /
    MYSQLPASSWORD / MYSQLDATABASE variables are used. Returns None when
    neither is set (the database is wired up in build step 2).
    """
    url = os.environ.get("DATABASE_URL", "").strip()
    if url:
        return parse_database_url(url)
    if os.environ.get("MYSQLHOST"):
        return {
            "host": os.environ["MYSQLHOST"],
            "port": int(os.environ.get("MYSQLPORT", "3306")),
            "user": os.environ.get("MYSQLUSER", ""),
            "password": os.environ.get("MYSQLPASSWORD", ""),
            "database": os.environ.get("MYSQLDATABASE", ""),
        }
    return None


def load_config():
    """Build the Flask config dict from the environment."""
    debug = _env_bool("FLASK_DEBUG")
    secret_key = os.environ.get("SECRET_KEY", "").strip()
    if not secret_key and debug:
        secret_key = "dev-only-insecure-key"

    return {
        "SECRET_KEY": secret_key,  # checked in create_app, after test overrides
        "DATABASE": database_settings(),
        "APP_TZ": os.environ.get("APP_TZ", "America/New_York"),
        "SCHEDULER_ENABLED": _env_bool("SCHEDULER_ENABLED"),
        "EMAIL_BACKEND": os.environ.get("EMAIL_BACKEND", "console").strip().lower(),
        "RESEND_API_KEY": os.environ.get("RESEND_API_KEY", ""),
        "EMAIL_FROM": os.environ.get("EMAIL_FROM", ""),
        "EMAIL_REDIRECT_TO": os.environ.get("EMAIL_REDIRECT_TO", ""),
        "DEALERSHIP_PHONE": os.environ.get("DEALERSHIP_PHONE", ""),
        # Session cookies (docs/04 section 5.2)
        "SESSION_COOKIE_HTTPONLY": True,
        "SESSION_COOKIE_SAMESITE": "Lax",
        "SESSION_COOKIE_SECURE": not debug,
        "PERMANENT_SESSION_LIFETIME": timedelta(hours=8),
    }
