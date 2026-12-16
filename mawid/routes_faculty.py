"""Faculty portal: Issue-3 availability, Issue-6 agenda, Issue-12 approve/decline/no-show, Issue-8 block dates."""
from flask import Blueprint, flash, g, redirect, render_template, request, url_for

from . import services as svc
from .clock import WEEKDAYS, now
from .db import get_db
from .features import enabled, requires_feature
from .security import role_required

bp = Blueprint("faculty", __name__, url_prefix="/faculty")

APPT_SQL = ("SELECT a.*, s.full_name AS student_name, s.university_id AS student_uid, c.code AS course_code "
            "FROM appointment a JOIN user s ON s.id = a.student_id LEFT JOIN course c ON c.id = a.course_id ")


@bp.route("/")
@role_required("faculty")
def dashboard():
    db = get_db()
    today = now().date().isoformat()
    agenda = db.execute(APPT_SQL + "WHERE a.faculty_id = ? AND a.date = ? AND a.status IN "
                        "('pending','confirmed','completed','no_show') ORDER BY a.start_time",
                        (g.user["id"], today)).fetchall()
    pending = []
    if enabled("approval"):
        pending = db.execute(APPT_SQL + "WHERE a.faculty_id = ? AND a.status = 'pending' AND a.date >= ? "
                             "ORDER BY a.date, a.start_time", (g.user["id"], today)).fetchall()
    week = db.execute("SELECT COUNT(*) FROM appointment WHERE faculty_id = ? AND status IN ('pending','confirmed') "
                      "AND date BETWEEN ? AND date(?, '+7 day')", (g.user["id"], today, today)).fetchone()[0]
    return render_template("faculty/dashboard.html", agenda=agenda, pending=pending, week=week,
                           today=now().date(), weekday=WEEKDAYS[now().weekday()])


@bp.route("/availability", methods=["GET", "POST"])
@role_required("faculty")
def availability():
    db = get_db()
    if request.method == "POST":
        try:
            svc.add_availability(db, g.user["id"], request.form.get("weekday"), request.form.get("start_time"),
                                 request.form.get("end_time"), request.form.get("slot_minutes"),
                                 request.form.get("location"))
            flash("Office-hour window added. Students can now see the new slots.", "success")
        except svc.BookingError as exc:
            flash(str(exc), "error")
        return redirect(url_for("faculty.availability"))
    windows = db.execute("SELECT * FROM availability WHERE faculty_id = ? ORDER BY "
                         "CASE weekday WHEN 6 THEN -1 ELSE weekday END, start_time", (g.user["id"],)).fetchall()
    profile = db.execute("SELECT * FROM faculty_profile WHERE user_id = ?", (g.user["id"],)).fetchone()
    return render_template("faculty/availability.html", windows=windows, profile=profile, WEEKDAYS=WEEKDAYS,
                           slot_starts=svc.slot_starts)


@bp.route("/availability/<int:window_id>/delete", methods=["POST"])
@role_required("faculty")
def delete_window(window_id):
    db = get_db()
    db.execute("DELETE FROM availability WHERE id = ? AND faculty_id = ?", (window_id, g.user["id"]))
    db.commit()
    flash("Office-hour window removed. Existing appointments are kept.", "info")
    return redirect(url_for("faculty.availability"))


@bp.route("/settings", methods=["POST"])
@role_required("faculty")
@requires_feature("approval")
def settings():
    db = get_db()
    auto = 1 if request.form.get("auto_confirm") == "1" else 0
    db.execute("UPDATE faculty_profile SET auto_confirm = ? WHERE user_id = ?", (auto, g.user["id"]))
    db.commit()
    flash("Booking confirmation mode saved.", "success")
    return redirect(url_for("faculty.availability"))


@bp.route("/appointments")
@role_required("faculty")
def appointments():
    db = get_db()
    status = request.args.get("status", "")
    date_str = request.args.get("date", "")
    sql = APPT_SQL + "WHERE a.faculty_id = ? "
    params = [g.user["id"]]
    if status:
        sql += "AND a.status = ? "
        params.append(status)
    if date_str:
        sql += "AND a.date = ? "
        params.append(date_str)
    else:
        sql += "AND a.date >= date(?, '-7 day') "
        params.append(now().date().isoformat())
    sql += "ORDER BY a.date, a.start_time LIMIT 100"
    rows = db.execute(sql, params).fetchall()
    return render_template("faculty/appointments.html", rows=rows, status=status, date=date_str,
                           now_str=now().strftime("%Y-%m-%d %H:%M"))


@bp.route("/appointments/<int:appt_id>/<action>", methods=["POST"])
@role_required("faculty")
def act(appt_id, action):
    try:
        svc.faculty_action(get_db(), appt_id, g.user["id"], action)
        flash({"confirm": "Appointment confirmed - the student has been notified.",
               "decline": "Request declined - the student has been notified.",
               "complete": "Meeting marked as completed.",
               "no_show": "Student marked as no-show."}[action], "success")
    except svc.BookingError as exc:
        flash(str(exc), "error")
    return redirect(request.form.get("back") if (request.form.get("back") or "").startswith("/faculty")
                    else url_for("faculty.appointments"))


@bp.route("/blocked", methods=["GET", "POST"])
@role_required("faculty")
@requires_feature("block_dates")
def blocked():
    db = get_db()
    if request.method == "POST":
        try:
            n = svc.block_date(db, g.user["id"], request.form.get("date"), request.form.get("reason"))
            flash(f"Date blocked. {n} affected appointment(s) were cancelled and the students notified.", "success")
        except svc.BookingError as exc:
            flash(str(exc), "error")
        return redirect(url_for("faculty.blocked"))
    rows = db.execute("SELECT * FROM blocked_date WHERE faculty_id = ? AND date >= ? ORDER BY date",
                      (g.user["id"], now().date().isoformat())).fetchall()
    return render_template("faculty/blocked.html", rows=rows, min_date=now().date().isoformat())


@bp.route("/blocked/<int:block_id>/delete", methods=["POST"])
@role_required("faculty")
@requires_feature("block_dates")
def unblock(block_id):
    svc.unblock_date(get_db(), g.user["id"], block_id)
    flash("Date unblocked - its slots are bookable again.", "info")
    return redirect(url_for("faculty.blocked"))
