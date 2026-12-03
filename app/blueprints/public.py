"""Public pages. Step 1 has only the health check; listings arrive in step 7."""

from flask import Blueprint, jsonify

bp = Blueprint("public", __name__)


@bp.get("/healthz")
def health():
    """Railway health check (docs/04 section 13.2).

    Step 2 adds a database check (SELECT 1) once the database is wired up.
    """
    return jsonify(status="ok")
