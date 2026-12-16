"""Mawid - office-hours booking prototype (CS3809, Umm Al-Qura University).

Application factory. The ``SPRINT`` setting switches on the features that were
delivered up to that sprint, so every sprint increment can still be run and
demonstrated exactly as it was reviewed (see ``features.py``).
"""
import os
import secrets
from datetime import timedelta

from flask import Flask, g, redirect, url_for
from markupsafe import Markup

from . import db as dbmod
from .features import enabled, FEATURES


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=False)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("MAWID_SECRET_KEY") or secrets.token_hex(32),
        DATABASE=os.environ.get("MAWID_DB", os.path.join(app.root_path, "..", "instance", "mawid.sqlite")),
        SPRINT=int(os.environ.get("MAWID_SPRINT", "3")),
        NOW=os.environ.get("MAWID_NOW") or None,          # fixed clock for demos/tests, ISO format
        BOOKING_WINDOW_DAYS=14,
        CANCEL_CUTOFF_HOURS=2,
        MAX_FAILED_LOGINS=5,
        LOCKOUT_MINUTES=15,
        SESSION_IDLE_MINUTES=30,
        CSRF_ENABLED=True,
        DEFAULT_IMPORT_PASSWORD=os.environ.get("MAWID_DEFAULT_IMPORT_PASSWORD") or "ChangeMe@2026",
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
        MAX_CONTENT_LENGTH=1 * 1024 * 1024,  # 1 MB upload limit (CSV import)
    )
    if test_config:
        app.config.update(test_config)
    os.makedirs(os.path.dirname(os.path.abspath(app.config["DATABASE"])), exist_ok=True)

    dbmod.init_app(app)

    from . import security
    security.init_app(app)

    from .routes_auth import bp as auth_bp
    from .routes_student import bp as student_bp
    from .routes_faculty import bp as faculty_bp
    from .routes_admin import bp as admin_bp
    from .routes_common import bp as common_bp
    app.register_blueprint(auth_bp)
    app.register_blueprint(student_bp)
    app.register_blueprint(faculty_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(common_bp)

    @app.context_processor
    def inject_globals():
        unread = 0
        user = g.get("user")
        if user is not None and enabled("notifications"):
            unread = dbmod.get_db().execute(
                "SELECT COUNT(*) FROM notification WHERE user_id = ? AND is_read = 0", (user["id"],)
            ).fetchone()[0]
        return {
            "has": enabled,
            "current_user": user,
            "unread_count": unread,
            "sprint": app.config["SPRINT"],
            "csrf_token": security.csrf_token,
            "csrf_field": lambda: Markup(
                f'<input type="hidden" name="csrf_token" value="{security.csrf_token()}">'),
        }

    @app.route("/")
    def index():
        user = g.get("user")
        if user is None:
            return redirect(url_for("auth.login"))
        return redirect(url_for(f"{user['role']}.dashboard"))

    app.jinja_env.globals["FEATURES"] = FEATURES
    return app
