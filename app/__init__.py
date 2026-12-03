"""Used Car Auction System: Flask application factory."""

import logging

from dotenv import load_dotenv
from flask import Flask

from app.config import load_config


def create_app(config_overrides=None):
    """Create and configure the Flask app.

    config_overrides lets tests replace settings without touching the
    environment.
    """
    load_dotenv()  # reads .env locally; does nothing on Railway (no .env file)

    app = Flask(__name__)
    # Railway terminates HTTPS at its proxy and forwards plain HTTP; trust one
    # proxy hop so request.is_secure, redirects and secure cookies are right.
    from werkzeug.middleware.proxy_fix import ProxyFix

    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
    app.config.update(load_config())
    if config_overrides:
        app.config.update(config_overrides)
    if not app.config["SECRET_KEY"]:
        raise RuntimeError(
            "SECRET_KEY is not set. Copy .env.example to .env for local "
            "development, or set it in the Railway service variables."
        )

    _configure_logging(app)

    from app import auth, cli, db, scheduler, templating

    db.init_app(app)
    cli.init_app(app)
    templating.init_app(app)
    auth.init_app(app)
    _init_csrf(app)
    scheduler.init_app(app)

    from app.blueprints.account import bp as account_bp
    from app.blueprints.admin import bp as admin_bp
    from app.blueprints.api import bp as api_bp
    from app.blueprints.auth import bp as auth_bp
    from app.blueprints.manager import bp as manager_bp
    from app.blueprints.public import bp as public_bp
    from app.blueprints.staff import bp as staff_bp

    app.register_blueprint(public_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(staff_bp)
    app.register_blueprint(manager_bp)
    app.register_blueprint(account_bp)
    app.register_blueprint(api_bp)
    app.register_blueprint(admin_bp)

    if app.debug or app.testing:
        from app.blueprints.dev import bp as dev_bp

        app.register_blueprint(dev_bp)  # style guide, never on Railway

    return app


def _init_csrf(app):
    """Every POST form carries a CSRF token (Flask-WTF, docs/04 section 4).

    A missing or expired token sends the person back to the form with a plain
    message instead of a bare 400 page.
    """
    from flask import flash, redirect, request, url_for
    from flask_wtf.csrf import CSRFError, CSRFProtect

    from app.services.validators import message

    CSRFProtect(app)

    @app.errorhandler(CSRFError)
    def csrf_failed(error):
        app.logger.info("CSRF_REJECTED path=%s reason=%s", request.path, error.description)
        flash(message("form_expired"), "error")
        if request.endpoint == "auth.logout":
            return redirect(url_for("public.home"))
        return redirect(request.full_path.rstrip("?"))


def _configure_logging(app):
    """Log to stdout so Railway captures it (docs/04 section 1, Logging)."""
    if not logging.getLogger().handlers:
        logging.basicConfig(
            level=logging.INFO,
            format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        )
    app.logger.setLevel(logging.INFO)
