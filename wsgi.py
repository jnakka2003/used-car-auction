"""Entry point for gunicorn (Railway) and `flask --app wsgi run` (local)."""

from app import create_app

app = create_app()
