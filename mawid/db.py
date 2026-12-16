"""SQLite access layer + demo data seeding."""
import os
import random
import sqlite3
from datetime import timedelta

import click
from flask import current_app, g
from werkzeug.security import generate_password_hash

DEMO_PASSWORD = os.environ.get("MAWID_DEMO_PASSWORD") or "Mawid@2026"


def get_db():
    if "db" not in g:
        conn = sqlite3.connect(current_app.config["DATABASE"], detect_types=0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        g.db = conn
    return g.db


def close_db(_exc=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def init_db(seed=True):
    db = get_db()
    with current_app.open_resource("schema.sql") as fh:
        db.executescript(fh.read().decode("utf8"))
    if seed:
        seed_demo_data(db)
    db.commit()


def init_app(app):
    app.teardown_appcontext(close_db)

    @app.cli.command("init-db")
    @click.option("--no-seed", is_flag=True, help="Create empty tables only.")
    def init_db_command(no_seed):
        """Re-create the database (and load demo data)."""
        init_db(seed=not no_seed)
        click.echo("Database initialised: " + os.path.abspath(current_app.config["DATABASE"]))


# --------------------------------------------------------------------------- demo data
def seed_demo_data(db):
    from .clock import now

    pw = generate_password_hash(DEMO_PASSWORD)
    sprint = current_app.config["SPRINT"]

    for name in ("Computer Science", "Information Systems", "Software Engineering"):
        db.execute("INSERT INTO department (name) VALUES (?)", (name,))
    dept = {r["name"]: r["id"] for r in db.execute("SELECT id, name FROM department")}

    courses = [
        ("CS3809", "Software Systems Implementation", "Computer Science"),
        ("CS3701", "Database Systems", "Computer Science"),
        ("CS2301", "Data Structures", "Computer Science"),
        ("CS3111", "Design and Analysis of Algorithms", "Computer Science"),
        ("IS2201", "Systems Analysis and Design", "Information Systems"),
        ("SE3402", "Software Testing and Quality", "Software Engineering"),
    ]
    for code, title, d in courses:
        db.execute("INSERT INTO course (code, title, department_id) VALUES (?, ?, ?)", (code, title, dept[d]))
    course = {r["code"]: r["id"] for r in db.execute("SELECT id, code FROM course")}

    def add_user(uid, name, email, role, d):
        cur = db.execute(
            "INSERT INTO user (university_id, full_name, email, role, department_id, password_hash) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (uid, name, email, role, dept.get(d), pw),
        )
        return cur.lastrowid

    # weekday numbers: 0=Mon 1=Tue 2=Wed 3=Thu 6=Sun (UQU week is Sun-Thu)
    faculty = [
        ("Example06", "Dr. Saeed Al-Harbi", "Computer Science", "Assistant Professor", "Building C - Room 2.14",
         0, ["CS3809", "CS3701"], [(6, "10:00", "12:00", 15), (1, "10:00", "11:00", 15)]),
        ("Example07", "Dr. Fahad Al-Otaibi", "Computer Science", "Associate Professor", "Building C - Room 3.02",
         0, ["CS2301", "CS3111"], [(0, "09:00", "10:30", 15), (2, "12:00", "13:00", 20)]),
        ("Example08", "Dr. Majed Al-Qurashi", "Information Systems", "Assistant Professor", "Building D - Room 1.20",
         1, ["IS2201", "CS3701"], [(6, "13:00", "14:00", 15), (3, "09:00", "10:00", 15)]),
        ("Example09", "Dr. Hani Al-Ghamdi", "Software Engineering", "Professor", "Building C - Room 4.11",
         0, ["SE3402", "CS3809"], [(1, "12:00", "13:30", 15)]),
    ]
    fac_ids = {}
    for uid, name, d, title, office, auto, codes, windows in faculty:
        fid = add_user(uid, name, uid.lower() + "@example.edu", "faculty", d)
        fac_ids[uid] = fid
        db.execute(
            "INSERT INTO faculty_profile (user_id, title, office, auto_confirm) VALUES (?, ?, ?, ?)",
            (fid, title, office, auto if sprint >= 2 else 1),
        )
        for code in codes:
            db.execute("INSERT INTO faculty_course (faculty_id, course_id) VALUES (?, ?)", (fid, course[code]))
        for wd, s, e, m in windows:
            db.execute(
                "INSERT INTO availability (faculty_id, weekday, start_time, end_time, slot_minutes, location) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (fid, wd, s, e, m, office),
            )

    students = [
        ("Example01", "Khalid Al-Shehri"),
        ("Example02", "Abdullah Al-Malki"),
        ("Example03", "Turki Al-Zahrani"),
        ("Example04", "Nawaf Al-Juhani"),
        ("Example05", "Yousef Al-Harthi"),
    ]
    stu_ids = [add_user(uid, name, f"{uid.lower()}@example.edu", "student", "Computer Science") for uid, name in students]
    add_user("Example10", "Eng. Yasser Al-Sulami (Coordinator)", "example10@example.edu", "admin", "Computer Science")

    # ---- appointment history (past 4 weeks) + a few upcoming bookings
    rng = random.Random(1448)
    today = now().date()
    reasons = [
        "Clarify sprint report requirements", "Questions about the ER diagram", "Review my test cases",
        "Discuss project idea", "Ask about midterm grade", "Help with SQL joins", "Feedback on mockups",
    ]
    windows = db.execute("SELECT * FROM availability").fetchall()
    ts = now().isoformat(sep=" ")
    for back in range(28, 0, -1):
        day = today - timedelta(days=back)
        for w in windows:
            if day.weekday() != w["weekday"]:
                continue
            for start in _slot_starts(w):
                if rng.random() > 0.55:
                    continue
                roll = rng.random()
                status = "completed" if roll < 0.70 else ("no_show" if roll < 0.85 else "cancelled")
                if sprint == 1:
                    if status == "cancelled":
                        continue
                    status = "completed"
                _insert_appt(db, w, rng.choice(stu_ids), day.isoformat(), start, rng.choice(reasons), status, ts,
                             course_id=_course_for(db, w["faculty_id"], rng))
    # today's agenda for Dr. Saeed (Tuesday window 10:00-11:00)
    for w in windows:
        if today.weekday() == w["weekday"] and w["faculty_id"] == fac_ids["Example06"]:
            starts = _slot_starts(w)
            _insert_appt(db, w, stu_ids[1], today.isoformat(), starts[1], "Questions about the ER diagram",
                         "confirmed", ts, course_id=course["CS3701"])
            _insert_appt(db, w, stu_ids[2], today.isoformat(), starts[2], "Review my test cases",
                         "pending" if sprint >= 2 else "confirmed", ts, course_id=course["CS3809"])
    # upcoming bookings for other faculty
    for offset in range(1, 8):
        day = today + timedelta(days=offset)
        for w in windows:
            if day.weekday() != w["weekday"] or w["faculty_id"] == fac_ids["Example06"]:
                continue
            for start in _slot_starts(w)[:2]:
                status = "confirmed" if (rng.random() < 0.5 or sprint == 1) else "pending"
                _insert_appt(db, w, rng.choice(stu_ids[1:]), day.isoformat(), start, rng.choice(reasons), status, ts,
                             course_id=_course_for(db, w["faculty_id"], rng))


def _course_for(db, faculty_id, rng):
    rows = db.execute("SELECT course_id FROM faculty_course WHERE faculty_id = ?", (faculty_id,)).fetchall()
    return rng.choice(rows)["course_id"] if rows else None


def _slot_starts(window):
    from datetime import datetime
    s = datetime.strptime(window["start_time"], "%H:%M")
    e = datetime.strptime(window["end_time"], "%H:%M")
    out = []
    while s + timedelta(minutes=window["slot_minutes"]) <= e:
        out.append(s.strftime("%H:%M"))
        s += timedelta(minutes=window["slot_minutes"])
    return out


def _insert_appt(db, window, student_id, date, start, reason, status, ts, course_id=None):
    from datetime import datetime
    end = (datetime.strptime(start, "%H:%M") + timedelta(minutes=window["slot_minutes"])).strftime("%H:%M")
    db.execute(
        "INSERT INTO appointment (faculty_id, student_id, course_id, date, start_time, end_time, location, reason, "
        "status, cancel_reason, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (window["faculty_id"], student_id, course_id, date, start, end, window["location"], reason, status,
         "Student cancelled" if status == "cancelled" else None, ts, ts),
    )
