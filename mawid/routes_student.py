"""Student portal: Issue-2 search, Issue-4 booking, Issue-5 cancel, Issue-9 waitlist, Issue-14 calendar."""
from flask import Blueprint, Response, abort, flash, g, redirect, render_template, request, url_for

from . import services as svc
from .clock import now
from .db import get_db
from .features import enabled, requires_feature
from .security import role_required

bp = Blueprint("student", __name__, url_prefix="/student")


@bp.route("/")
@role_required("student")
def dashboard():
    db = get_db()
    today = now().date().isoformat()
    upcoming = db.execute(
        "SELECT a.*, f.full_name AS faculty_name, c.code AS course_code FROM appointment a "
        "JOIN user f ON f.id = a.faculty_id LEFT JOIN course c ON c.id = a.course_id "
        "WHERE a.student_id = ? AND a.status IN ('pending','confirmed') AND a.date >= ? "
        "ORDER BY a.date, a.start_time LIMIT 5", (g.user["id"], today)).fetchall()
    notes = []
    if enabled("notifications"):
        notes = db.execute("SELECT * FROM notification WHERE user_id = ? ORDER BY id DESC LIMIT 4",
                           (g.user["id"],)).fetchall()
    departments = db.execute("SELECT * FROM department ORDER BY name").fetchall()
    return render_template("student/dashboard.html", upcoming=upcoming, notes=notes, departments=departments)


@bp.route("/search")
@role_required("student")
def search():
    db = get_db()
    q = request.args.get("q", "")
    dep = request.args.get("department", "")
    course = request.args.get("course", "")
    results = svc.search_faculty(db, q, dep, course)
    return render_template("student/search.html", results=results, q=q, dep=dep, course=course,
                           departments=db.execute("SELECT * FROM department ORDER BY name").fetchall(),
                           courses=db.execute("SELECT * FROM course ORDER BY code").fetchall())


@bp.route("/faculty/<int:faculty_id>")
@role_required("student")
def faculty(faculty_id):
    db = get_db()
    fac = db.execute(
        "SELECT u.*, d.name AS department, p.title, p.office FROM user u LEFT JOIN department d "
        "ON d.id = u.department_id LEFT JOIN faculty_profile p ON p.user_id = u.id "
        "WHERE u.id = ? AND u.role = 'faculty' AND u.is_active = 1", (faculty_id,)).fetchone()
    if fac is None:
        abort(404)
    courses = db.execute("SELECT c.* FROM course c JOIN faculty_course fc ON fc.course_id = c.id "
                         "WHERE fc.faculty_id = ? ORDER BY c.code", (faculty_id,)).fetchall()
    days = svc.generate_slots(db, faculty_id, student_id=g.user["id"])
    return render_template("student/faculty.html", fac=fac, courses=courses, days=days)


@bp.route("/book", methods=["GET", "POST"])
@role_required("student")
def book():
    db = get_db()
    src = request.form if request.method == "POST" else request.args
    try:
        faculty_id = int(src.get("faculty_id", ""))
    except ValueError:
        abort(400)
    date_str, start = src.get("date", ""), src.get("start", "")
    fac = db.execute("SELECT u.*, p.office FROM user u LEFT JOIN faculty_profile p ON p.user_id = u.id "
                     "WHERE u.id = ? AND u.role = 'faculty'", (faculty_id,)).fetchone()
    if fac is None:
        abort(404)
    window, end = svc.find_slot(db, faculty_id, date_str, start)
    courses = db.execute("SELECT c.* FROM course c JOIN faculty_course fc ON fc.course_id = c.id "
                         "WHERE fc.faculty_id = ? ORDER BY c.code", (faculty_id,)).fetchall()
    if request.method == "POST":
        try:
            svc.book(db, g.user["id"], faculty_id, date_str, start, request.form.get("reason"),
                     request.form.get("course_id"))
        except svc.BookingError as exc:
            flash(str(exc), "error")
            return render_template("student/book.html", fac=fac, date=date_str, start=start, end=end,
                                   window=window, courses=courses, form=request.form), 409
        flash(f"Appointment booked with {fac['full_name']} on {date_str} at {start}.", "success")
        return redirect(url_for("student.appointments"))
    if window is None:
        flash("This slot does not exist.", "error")
        return redirect(url_for("student.faculty", faculty_id=faculty_id))
    return render_template("student/book.html", fac=fac, date=date_str, start=start, end=end, window=window,
                           courses=courses, form={})


@bp.route("/appointments")
@role_required("student")
def appointments():
    db = get_db()
    today = now().date().isoformat()
    base = ("SELECT a.*, f.full_name AS faculty_name, c.code AS course_code FROM appointment a "
            "JOIN user f ON f.id = a.faculty_id LEFT JOIN course c ON c.id = a.course_id WHERE a.student_id = ? ")
    upcoming = db.execute(base + "AND a.status IN ('pending','confirmed') AND a.date >= ? "
                          "ORDER BY a.date, a.start_time", (g.user["id"], today)).fetchall()
    history = db.execute(base + "AND NOT (a.status IN ('pending','confirmed') AND a.date >= ?) "
                         "ORDER BY a.date DESC, a.start_time DESC LIMIT 15", (g.user["id"], today)).fetchall()
    waitlist = []
    if enabled("waitlist"):
        waitlist = db.execute(
            "SELECT w.*, f.full_name AS faculty_name, (SELECT COUNT(*) FROM waitlist_entry x WHERE "
            "x.faculty_id = w.faculty_id AND x.date = w.date AND x.start_time = w.start_time AND "
            "(x.created_at < w.created_at OR (x.created_at = w.created_at AND x.id <= w.id))) AS position "
            "FROM waitlist_entry w JOIN user f ON f.id = w.faculty_id WHERE w.student_id = ? ORDER BY w.date",
            (g.user["id"],)).fetchall()
    return render_template("student/appointments.html", upcoming=upcoming, history=history, waitlist=waitlist)


@bp.route("/appointments/<int:appt_id>/cancel", methods=["POST"])
@role_required("student")
@requires_feature("cancel")
def cancel(appt_id):
    try:
        svc.cancel_by_student(get_db(), appt_id, g.user["id"])
        flash("Appointment cancelled. The slot is now free for other students.", "success")
    except svc.BookingError as exc:
        flash(str(exc), "error")
    return redirect(url_for("student.appointments"))


@bp.route("/appointments/<int:appt_id>/calendar.ics")
@role_required("student")
@requires_feature("ics")
def ics(appt_id):
    appt = svc.get_appointment(get_db(), appt_id)
    if appt is None or appt["student_id"] != g.user["id"]:
        abort(404)
    return Response(svc.to_ics(appt), mimetype="text/calendar",
                    headers={"Content-Disposition": f"attachment; filename=mawid-{appt_id}.ics"})


@bp.route("/waitlist", methods=["POST"])
@role_required("student")
@requires_feature("waitlist")
def join_waitlist():
    try:
        faculty_id = int(request.form.get("faculty_id", ""))
    except ValueError:
        abort(400)
    try:
        pos = svc.join_waitlist(get_db(), g.user["id"], faculty_id, request.form.get("date"),
                                request.form.get("start"), request.form.get("reason"))
        flash(f"You joined the waitlist (position {pos}). You will be booked automatically if the slot is freed.",
              "success")
    except svc.BookingError as exc:
        flash(str(exc), "error")
    return redirect(url_for("student.faculty", faculty_id=faculty_id))


@bp.route("/waitlist/<int:entry_id>/leave", methods=["POST"])
@role_required("student")
@requires_feature("waitlist")
def leave_waitlist(entry_id):
    svc.leave_waitlist(get_db(), g.user["id"], entry_id)
    flash("You left the waitlist.", "info")
    return redirect(url_for("student.appointments"))
