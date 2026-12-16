"""Shared pages: notification centre (Issue-7) and error pages."""
from flask import Blueprint, g, redirect, render_template, url_for

from .db import get_db
from .features import requires_feature
from .security import role_required

bp = Blueprint("common", __name__)


@bp.route("/notifications")
@role_required("student", "faculty", "admin")
@requires_feature("notifications")
def notifications():
    db = get_db()
    rows = db.execute("SELECT * FROM notification WHERE user_id = ? ORDER BY id DESC LIMIT 50",
                      (g.user["id"],)).fetchall()
    return render_template("notifications.html", rows=rows)


@bp.route("/notifications/read", methods=["POST"])
@role_required("student", "faculty", "admin")
@requires_feature("notifications")
def mark_read():
    db = get_db()
    db.execute("UPDATE notification SET is_read = 1 WHERE user_id = ?", (g.user["id"],))
    db.commit()
    return redirect(url_for("common.notifications"))


@bp.app_errorhandler(403)
def forbidden(_e):
    return render_template("error.html", code=403,
                           message="You do not have permission to open this page."), 403


@bp.app_errorhandler(404)
def not_found(_e):
    return render_template("error.html", code=404, message="Page not found."), 404


@bp.app_errorhandler(400)
def bad_request(e):
    return render_template("error.html", code=400, message=getattr(e, "description", "Bad request.")), 400
