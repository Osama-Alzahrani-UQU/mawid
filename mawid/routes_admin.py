"""Admin portal (Sprint 3): Issue-10 manage users/courses + CSV import, Issue-11 usage reports."""
import csv
import io
import re
import sqlite3

from flask import Blueprint, current_app, flash, g, redirect, render_template, request, url_for
from werkzeug.security import generate_password_hash

from . import services as svc
from .db import get_db
from .features import requires_feature
from .security import role_required

bp = Blueprint("admin", __name__, url_prefix="/admin")

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$", re.I)


def _create_user(db, uid, name, email, role, department, password=None):
    uid, name, email, role = (uid or "").strip(), (name or "").strip(), (email or "").strip().lower(), \
        (role or "").strip().lower()
    if not uid or not name:
        raise svc.BookingError("University ID and full name are required.")
    if not EMAIL_RE.match(email):
        raise svc.BookingError(f"Invalid e-mail address: {email or '(empty)'}")
    if role not in ("student", "faculty", "admin"):
        raise svc.BookingError(f"Invalid role: {role or '(empty)'}")
    dep = db.execute("SELECT id FROM department WHERE name = ?", ((department or "").strip(),)).fetchone()
    if db.execute("SELECT 1 FROM user WHERE LOWER(university_id) = LOWER(?)", (uid,)).fetchone():
        raise svc.BookingError(f"A user with ID {uid} or e-mail {email} already exists.")
    pw = password or current_app.config["DEFAULT_IMPORT_PASSWORD"]
    try:
        cur = db.execute("INSERT INTO user (university_id, full_name, email, role, department_id, password_hash) "
                         "VALUES (?, ?, ?, ?, ?, ?)",
                         (uid, name[:80], email, role, dep["id"] if dep else None, generate_password_hash(pw)))
    except sqlite3.IntegrityError:
        raise svc.BookingError(f"A user with ID {uid} or e-mail {email} already exists.")
    if role == "faculty":
        db.execute("INSERT INTO faculty_profile (user_id) VALUES (?)", (cur.lastrowid,))
    return cur.lastrowid


@bp.route("/")
@role_required("admin")
@requires_feature("admin")
def dashboard():
    db = get_db()
    counts = {r["role"]: r["n"] for r in db.execute("SELECT role, COUNT(*) AS n FROM user WHERE is_active = 1 "
                                                     "GROUP BY role")}
    report = svc.usage_report(db)
    return render_template("admin/dashboard.html", counts=counts, report=report,
                           courses=db.execute("SELECT COUNT(*) FROM course").fetchone()[0])


@bp.route("/users", methods=["GET", "POST"])
@role_required("admin")
@requires_feature("admin")
def users():
    db = get_db()
    if request.method == "POST":
        try:
            _create_user(db, request.form.get("university_id"), request.form.get("full_name"),
                         request.form.get("email"), request.form.get("role"), request.form.get("department"),
                         request.form.get("password") or None)
            db.commit()
            flash("User account created.", "success")
        except svc.BookingError as exc:
            flash(str(exc), "error")
        return redirect(url_for("admin.users"))
    role = request.args.get("role", "")
    q = (request.args.get("q") or "").strip()
    sql = ("SELECT u.*, d.name AS department FROM user u LEFT JOIN department d ON d.id = u.department_id "
           "WHERE 1 = 1 ")
    params = []
    if role:
        sql += "AND u.role = ? "
        params.append(role)
    if q:
        sql += "AND (u.full_name LIKE ? OR u.university_id LIKE ?) "
        params += [f"%{q}%", f"%{q}%"]
    rows = db.execute(sql + "ORDER BY u.role, u.full_name", params).fetchall()
    return render_template("admin/users.html", rows=rows, role=role, q=q,
                           departments=db.execute("SELECT * FROM department ORDER BY name").fetchall())


@bp.route("/users/<int:user_id>/toggle", methods=["POST"])
@role_required("admin")
@requires_feature("admin")
def toggle_user(user_id):
    db = get_db()
    if user_id == g.user["id"]:
        flash("You cannot deactivate your own account.", "error")
        return redirect(url_for("admin.users"))
    db.execute("UPDATE user SET is_active = 1 - is_active, failed_attempts = 0, locked_until = NULL WHERE id = ?",
               (user_id,))
    db.commit()
    flash("Account status updated.", "success")
    return redirect(url_for("admin.users"))


@bp.route("/import", methods=["GET", "POST"])
@role_required("admin")
@requires_feature("admin")
def import_csv():
    db = get_db()
    report = None
    if request.method == "POST":
        kind = request.form.get("kind")
        upload = request.files.get("file")
        if not upload or not upload.filename.lower().endswith(".csv"):
            flash("Please choose a .csv file.", "error")
            return redirect(url_for("admin.import_csv"))
        text = upload.read().decode("utf-8-sig", errors="replace")
        reader = csv.DictReader(io.StringIO(text))
        created, errors = 0, []
        for line_no, row in enumerate(reader, start=2):
            try:
                if kind == "courses":
                    dep = db.execute("SELECT id FROM department WHERE name = ?",
                                     ((row.get("department") or "").strip(),)).fetchone()
                    code = (row.get("code") or "").strip().upper()
                    title = (row.get("title") or "").strip()
                    if not code or not title:
                        raise svc.BookingError("code and title are required")
                    try:
                        db.execute("INSERT INTO course (code, title, department_id) VALUES (?, ?, ?)",
                                   (code, title[:100], dep["id"] if dep else None))
                    except sqlite3.IntegrityError:
                        raise svc.BookingError(f"course {code} already exists")
                else:
                    _create_user(db, row.get("university_id"), row.get("full_name"), row.get("email"),
                                 row.get("role"), row.get("department"))
                created += 1
            except svc.BookingError as exc:
                errors.append(f"Line {line_no}: {exc}")
        db.commit()
        report = {"kind": kind, "created": created, "errors": errors}
        flash(f"Import finished: {created} record(s) created, {len(errors)} skipped.",
              "success" if not errors else "warning")
    return render_template("admin/import.html", report=report)


@bp.route("/courses", methods=["GET", "POST"])
@role_required("admin")
@requires_feature("admin")
def courses():
    db = get_db()
    if request.method == "POST":
        try:
            db.execute("INSERT OR IGNORE INTO faculty_course (faculty_id, course_id) VALUES (?, ?)",
                       (int(request.form["faculty_id"]), int(request.form["course_id"])))
            db.commit()
            flash("Course assigned to faculty member.", "success")
        except (KeyError, ValueError):
            flash("Choose a faculty member and a course.", "error")
        return redirect(url_for("admin.courses"))
    rows = db.execute(
        "SELECT c.*, d.name AS department, GROUP_CONCAT(u.full_name, ', ') AS teachers FROM course c "
        "LEFT JOIN department d ON d.id = c.department_id LEFT JOIN faculty_course fc ON fc.course_id = c.id "
        "LEFT JOIN user u ON u.id = fc.faculty_id GROUP BY c.id ORDER BY c.code").fetchall()
    faculty = db.execute("SELECT id, full_name FROM user WHERE role = 'faculty' AND is_active = 1 "
                         "ORDER BY full_name").fetchall()
    return render_template("admin/courses.html", rows=rows, faculty=faculty)


@bp.route("/reports")
@role_required("admin")
@requires_feature("reports")
def reports():
    date_from = request.args.get("from") or None
    date_to = request.args.get("to") or None
    report = svc.usage_report(get_db(), date_from, date_to)
    peak = max([n for _, n in report["by_weekday"]] + [1])
    return render_template("admin/reports.html", report=report, peak=peak, date_from=date_from or "",
                           date_to=date_to or "")
