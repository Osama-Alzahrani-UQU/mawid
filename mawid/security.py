"""Authentication, role-based authorisation, CSRF and session hardening."""
import hmac
import secrets
from datetime import datetime, timedelta
from functools import wraps

from flask import abort, current_app, flash, g, redirect, request, session, url_for

from .clock import now
from .db import get_db
from .features import enabled


def csrf_token():
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(32)
    return session["csrf"]


def init_app(app):
    @app.before_request
    def load_user_and_guard():
        g.user = None
        uid = session.get("uid")
        if uid is not None:
            # Idle-session timeout (Issue-13, Sprint 2)
            if enabled("hardening"):
                last = session.get("last_seen")
                if last and now() - datetime.fromisoformat(last) > timedelta(
                        minutes=current_app.config["SESSION_IDLE_MINUTES"]):
                    session.clear()
                    flash("Your session expired after inactivity. Please log in again.", "warning")
                    return redirect(url_for("auth.login"))
                session["last_seen"] = now().isoformat()
            user = get_db().execute("SELECT * FROM user WHERE id = ? AND is_active = 1", (uid,)).fetchone()
            if user is None:
                session.clear()
            else:
                g.user = user

        # CSRF protection for every state-changing request (Issue-13, Sprint 2)
        if request.method == "POST" and enabled("hardening") and current_app.config["CSRF_ENABLED"]:
            sent = request.form.get("csrf_token", "")
            if not sent or not hmac.compare_digest(sent, session.get("csrf", "")):
                abort(400, description="Invalid or missing CSRF token.")

    @app.after_request
    def security_headers(resp):
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("X-Frame-Options", "DENY")
        resp.headers.setdefault("Referrer-Policy", "same-origin")
        resp.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; form-action 'self'",
        )
        return resp


def role_required(*roles):
    """Allow only logged-in users whose role is in *roles* (RBAC)."""
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if g.get("user") is None:
                flash("Please log in first.", "warning")
                return redirect(url_for("auth.login", next=request.path))
            if g.user["role"] not in roles:
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return decorator
