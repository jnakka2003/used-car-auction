"""Public pages. So far only the health check; listings arrive in step 7."""

from flask import Blueprint, current_app, jsonify

from app.db import query_one

bp = Blueprint("public", __name__)


@bp.get("/healthz")
def health():
    """Railway health check (docs/04 section 13.2): the app and its database."""
    try:
        query_one("SELECT 1 AS ok")
    except Exception:
        current_app.logger.exception("HEALTH_CHECK database unreachable")
        return jsonify(status="error", database="unreachable"), 503
    return jsonify(status="ok", database="ok")
