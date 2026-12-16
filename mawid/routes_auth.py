"""Issue-1 (login) and Issue-11 (account protection)."""
from datetime import datetime, timedelta

from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

from .clock import now
from .db import get_db
from .features import enabled

bp = Blueprint("auth", __name__)


def _safe_next(target):
    if target and target.startswith("/") and not target.startswith("//"):
        return target
    return None


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        uid = (request.form.get("university_id") or "").strip()
        password = request.form.get("password") or ""
        db = get_db()
        user = db.execute("SELECT * FROM user WHERE LOWER(university_id) = LOWER(?)", (uid,)).fetchone()
        error = "Invalid university ID or password."
        if user is not None and not user["is_active"]:
            error = "This account has been deactivated. Please contact the department coordinator."
        elif user is not None:
            locked = user["locked_until"] and datetime.fromisoformat(user["locked_until"]) > now()
            if enabled("hardening") and locked:
                until = datetime.fromisoformat(user["locked_until"]).strftime("%H:%M")
                error = f"Too many failed attempts. Your account is locked until {until}."
            elif check_password_hash(user["password_hash"], password):
                db.execute("UPDATE user SET failed_attempts = 0, locked_until = NULL WHERE id = ?", (user["id"],))
                db.commit()
                session.clear()                      # new session id -> prevents session fixation
                session.permanent = True
                session["uid"] = user["id"]
                session["last_seen"] = now().isoformat()
                return redirect(_safe_next(request.args.get("next")) or url_for(f"{user['role']}.dashboard"))
            elif enabled("hardening"):
                attempts = user["failed_attempts"] + 1
                limit = current_app.config["MAX_FAILED_LOGINS"]
                if attempts >= limit:
                    until = now() + timedelta(minutes=current_app.config["LOCKOUT_MINUTES"])
                    db.execute("UPDATE user SET failed_attempts = 0, locked_until = ? WHERE id = ?",
                               (until.isoformat(sep=" "), user["id"]))
                    error = f"Too many failed attempts. Your account is locked until {until.strftime('%H:%M')}."
                else:
                    db.execute("UPDATE user SET failed_attempts = ? WHERE id = ?", (attempts, user["id"]))
                    error += f" ({limit - attempts} attempt(s) left before the account is locked.)"
                db.commit()
        flash(error, "error")
        return render_template("login.html", university_id=uid), 401
    return render_template("login.html")


@bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))
