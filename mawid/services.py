"""Business-logic layer: booking rules, notifications, reports, calendar export.

Routes never touch booking rules directly - they call these functions, which
keeps the rules in one place and makes them unit-testable.
"""
import sqlite3
from collections import defaultdict
from datetime import date as date_cls, datetime, timedelta

from flask import current_app

from .clock import WEEKDAYS, now, parse_dt, stamp
from .features import enabled

ACTIVE = ("pending", "confirmed")


class BookingError(Exception):
    """Raised when a request breaks a booking rule; message is shown to the user."""


# --------------------------------------------------------------------------- notifications
def notify(db, user_id, kind, message):
    """In-app notification + simulated e-mail (Issue-7). No-op before Sprint 2."""
    if not enabled("notifications"):
        return
    ts = stamp()
    db.execute("INSERT INTO notification (user_id, kind, message, created_at) VALUES (?, ?, ?, ?)",
               (user_id, kind, message, ts))
    email = db.execute("SELECT email FROM user WHERE id = ?", (user_id,)).fetchone()
    if email:
        db.execute("INSERT INTO email_outbox (to_email, subject, body, created_at) VALUES (?, ?, ?, ?)",
                   (email["email"], f"[Mawid] {kind.replace('_', ' ').title()}", message, ts))


# --------------------------------------------------------------------------- availability / slots
def slot_starts(window):
    s = datetime.strptime(window["start_time"], "%H:%M")
    e = datetime.strptime(window["end_time"], "%H:%M")
    step = timedelta(minutes=window["slot_minutes"])
    out = []
    while s + step <= e:
        out.append((s.strftime("%H:%M"), (s + step).strftime("%H:%M")))
        s += step
    return out


def validate_window(weekday, start, end, minutes):
    try:
        weekday = int(weekday)
        minutes = int(minutes)
        s = datetime.strptime(start, "%H:%M")
        e = datetime.strptime(end, "%H:%M")
    except (TypeError, ValueError):
        raise BookingError("Please enter a valid day, time range and slot length.")
    if weekday not in range(7):
        raise BookingError("Invalid weekday.")
    if not 5 <= minutes <= 120:
        raise BookingError("Slot length must be between 5 and 120 minutes.")
    if s >= e:
        raise BookingError("End time must be after start time.")
    if (e - s) < timedelta(minutes=minutes):
        raise BookingError("The time range is shorter than one slot.")
    return weekday, start, end, minutes


def add_availability(db, faculty_id, weekday, start, end, minutes, location):
    weekday, start, end, minutes = validate_window(weekday, start, end, minutes)
    overlap = db.execute(
        "SELECT 1 FROM availability WHERE faculty_id = ? AND weekday = ? AND NOT (end_time <= ? OR start_time >= ?)",
        (faculty_id, weekday, start, end),
    ).fetchone()
    if overlap:
        raise BookingError(f"This window overlaps an existing {WEEKDAYS[weekday]} window.")
    db.execute(
        "INSERT INTO availability (faculty_id, weekday, start_time, end_time, slot_minutes, location) "
        "VALUES (?, ?, ?, ?, ?, ?)", (faculty_id, weekday, start, end, minutes, (location or "").strip()[:80]))
    db.commit()


def find_slot(db, faculty_id, date_str, start):
    """Return (window, end_time) if *start* on *date_str* is a real slot of this faculty member."""
    try:
        day = date_cls.fromisoformat(date_str)
    except (TypeError, ValueError):
        return None, None
    for w in db.execute("SELECT * FROM availability WHERE faculty_id = ? AND weekday = ?",
                        (faculty_id, day.weekday())):
        for s, e in slot_starts(w):
            if s == start:
                return w, e
    return None, None


def is_blocked(db, faculty_id, date_str):
    if not enabled("block_dates"):
        return False
    return db.execute("SELECT 1 FROM blocked_date WHERE faculty_id = ? AND date = ?",
                      (faculty_id, date_str)).fetchone() is not None


def generate_slots(db, faculty_id, student_id=None, days=None):
    """Concrete bookable slots for the next *days* days, grouped by date."""
    days = days or current_app.config["BOOKING_WINDOW_DAYS"]
    current = now()
    windows = db.execute("SELECT * FROM availability WHERE faculty_id = ? ORDER BY start_time",
                         (faculty_id,)).fetchall()
    taken = {
        (r["date"], r["start_time"]): r
        for r in db.execute(
            "SELECT id, date, start_time, student_id, status FROM appointment "
            "WHERE faculty_id = ? AND status IN ('pending','confirmed') AND date >= ?",
            (faculty_id, current.date().isoformat()))
    }
    waitlisted = set()
    if student_id and enabled("waitlist"):
        waitlisted = {(r["date"], r["start_time"]) for r in db.execute(
            "SELECT date, start_time FROM waitlist_entry WHERE faculty_id = ? AND student_id = ?",
            (faculty_id, student_id))}
    grouped = []
    for offset in range(days + 1):
        day = current.date() + timedelta(days=offset)
        ds = day.isoformat()
        if is_blocked(db, faculty_id, ds):
            continue
        slots = []
        for w in windows:
            if w["weekday"] != day.weekday():
                continue
            for s, e in slot_starts(w):
                if parse_dt(ds, s) <= current:
                    continue
                appt = taken.get((ds, s))
                state = "free"
                if appt is not None:
                    state = "mine" if student_id and appt["student_id"] == student_id else "taken"
                slots.append({"date": ds, "start": s, "end": e, "location": w["location"], "state": state,
                              "waitlisted": (ds, s) in waitlisted})
        if slots:
            grouped.append({"date": ds, "weekday": WEEKDAYS[day.weekday()], "slots": slots})
    return grouped


# --------------------------------------------------------------------------- booking
def clean_reason(reason):
    reason = (reason or "").strip()
    if len(reason) < 5:
        raise BookingError("Please describe the reason for the meeting (at least 5 characters).")
    if len(reason) > 300:
        raise BookingError("Reason is too long (maximum 300 characters).")
    return reason


def book(db, student_id, faculty_id, date_str, start, reason, course_id=None, commit=True):
    reason = clean_reason(reason)
    window, end = find_slot(db, faculty_id, date_str, start)
    if window is None:
        raise BookingError("This time is not one of the faculty member's office-hour slots.")
    start_dt = parse_dt(date_str, start)
    current = now()
    if start_dt <= current:
        raise BookingError("You cannot book a slot in the past.")
    if start_dt.date() > current.date() + timedelta(days=current_app.config["BOOKING_WINDOW_DAYS"]):
        raise BookingError("Bookings open only %d days in advance." % current_app.config["BOOKING_WINDOW_DAYS"])
    if is_blocked(db, faculty_id, date_str):
        raise BookingError("The faculty member is not available on this date.")
    clash = db.execute(
        "SELECT 1 FROM appointment WHERE student_id = ? AND date = ? AND status IN ('pending','confirmed') "
        "AND NOT (end_time <= ? OR start_time >= ?)", (student_id, date_str, start, end)).fetchone()
    if clash:
        raise BookingError("You already have another appointment at this time.")
    same_day = db.execute(
        "SELECT 1 FROM appointment WHERE student_id = ? AND faculty_id = ? AND date = ? "
        "AND status IN ('pending','confirmed')", (student_id, faculty_id, date_str)).fetchone()
    if same_day:
        raise BookingError("You already have an appointment with this faculty member on this day.")
    if course_id in ("", None):
        course_id = None
    else:
        course_id = int(course_id)

    auto = True
    if enabled("approval"):
        prof = db.execute("SELECT auto_confirm FROM faculty_profile WHERE user_id = ?", (faculty_id,)).fetchone()
        auto = bool(prof and prof["auto_confirm"])
    status = "confirmed" if auto else "pending"
    ts = stamp()
    try:
        cur = db.execute(
            "INSERT INTO appointment (faculty_id, student_id, course_id, date, start_time, end_time, location, "
            "reason, status, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (faculty_id, student_id, course_id, date_str, start, end, window["location"], reason, status, ts, ts))
    except sqlite3.IntegrityError:
        # The partial UNIQUE index guarantees no double booking even under concurrent requests.
        raise BookingError("Sorry, this slot has just been booked by another student.")
    appt_id = cur.lastrowid
    student = db.execute("SELECT full_name FROM user WHERE id = ?", (student_id,)).fetchone()
    faculty = db.execute("SELECT full_name FROM user WHERE id = ?", (faculty_id,)).fetchone()
    when = f"{date_str} {start}"
    if status == "pending":
        notify(db, faculty_id, "new_request", f"{student['full_name']} requested an appointment on {when}.")
        notify(db, student_id, "request_sent", f"Your request with {faculty['full_name']} on {when} is awaiting confirmation.")
    else:
        notify(db, faculty_id, "new_booking", f"{student['full_name']} booked {when}.")
        notify(db, student_id, "confirmed", f"Your appointment with {faculty['full_name']} on {when} is confirmed.")
    if commit:
        db.commit()
    return appt_id


def get_appointment(db, appt_id):
    return db.execute(
        "SELECT a.*, s.full_name AS student_name, s.university_id AS student_uid, f.full_name AS faculty_name, "
        "c.code AS course_code FROM appointment a JOIN user s ON s.id = a.student_id "
        "JOIN user f ON f.id = a.faculty_id LEFT JOIN course c ON c.id = a.course_id WHERE a.id = ?",
        (appt_id,)).fetchone()


def _set_status(db, appt_id, status, cancel_reason=None):
    db.execute("UPDATE appointment SET status = ?, cancel_reason = COALESCE(?, cancel_reason), updated_at = ? "
               "WHERE id = ?", (status, cancel_reason, stamp(), appt_id))


def cancel_by_student(db, appt_id, student_id):
    appt = get_appointment(db, appt_id)
    if appt is None or appt["student_id"] != student_id:
        raise BookingError("Appointment not found.")
    if appt["status"] not in ACTIVE:
        raise BookingError("Only upcoming appointments can be cancelled.")
    cutoff = timedelta(hours=current_app.config["CANCEL_CUTOFF_HOURS"])
    if parse_dt(appt["date"], appt["start_time"]) - now() < cutoff:
        raise BookingError("Appointments can only be cancelled at least %d hours before they start."
                           % current_app.config["CANCEL_CUTOFF_HOURS"])
    _set_status(db, appt_id, "cancelled", "Cancelled by student")
    notify(db, appt["faculty_id"], "cancelled",
           f"{appt['student_name']} cancelled the appointment on {appt['date']} {appt['start_time']}.")
    notify(db, student_id, "cancelled", f"You cancelled your appointment on {appt['date']} {appt['start_time']}.")
    release_slot(db, appt["faculty_id"], appt["date"], appt["start_time"])
    db.commit()


FACULTY_TRANSITIONS = {
    "confirm": ("pending", "confirmed"),
    "decline": ("pending", "declined"),
    "complete": ("confirmed", "completed"),
    "no_show": ("confirmed", "no_show"),
}


def faculty_action(db, appt_id, faculty_id, action):
    if action not in FACULTY_TRANSITIONS:
        raise BookingError("Unknown action.")
    if action in ("confirm", "decline", "no_show") and not enabled("approval"):
        raise BookingError("This action is not available yet.")
    appt = get_appointment(db, appt_id)
    if appt is None or appt["faculty_id"] != faculty_id:
        raise BookingError("Appointment not found.")
    required, new = FACULTY_TRANSITIONS[action]
    if appt["status"] != required:
        raise BookingError(f"Cannot {action.replace('_', ' ')} an appointment that is {appt['status']}.")
    if action in ("complete", "no_show") and parse_dt(appt["date"], appt["start_time"]) > now():
        raise BookingError("You can only mark an appointment after its start time.")
    _set_status(db, appt_id, new)
    when = f"{appt['date']} {appt['start_time']}"
    messages = {
        "confirmed": f"{appt['faculty_name']} confirmed your appointment on {when}.",
        "declined": f"{appt['faculty_name']} declined your appointment request on {when}.",
        "completed": f"Your meeting with {appt['faculty_name']} on {when} was marked as completed.",
        "no_show": f"You were marked as absent (no-show) for {when}.",
    }
    notify(db, appt["student_id"], new, messages[new])
    if new == "declined":
        release_slot(db, appt["faculty_id"], appt["date"], appt["start_time"])
    db.commit()


def block_date(db, faculty_id, date_str, reason):
    try:
        day = date_cls.fromisoformat(date_str)
    except (TypeError, ValueError):
        raise BookingError("Please choose a valid date.")
    if day < now().date():
        raise BookingError("You cannot block a date in the past.")
    reason = (reason or "").strip()[:120] or "Not available"
    try:
        db.execute("INSERT INTO blocked_date (faculty_id, date, reason) VALUES (?, ?, ?)",
                   (faculty_id, date_str, reason))
    except sqlite3.IntegrityError:
        raise BookingError("This date is already blocked.")
    affected = db.execute(
        "SELECT * FROM appointment WHERE faculty_id = ? AND date = ? AND status IN ('pending','confirmed')",
        (faculty_id, date_str)).fetchall()
    fac = db.execute("SELECT full_name FROM user WHERE id = ?", (faculty_id,)).fetchone()
    for a in affected:
        _set_status(db, a["id"], "cancelled", f"Faculty unavailable: {reason}")
        notify(db, a["student_id"], "cancelled",
               f"{fac['full_name']} is unavailable on {date_str} ({reason}). Your {a['start_time']} appointment "
               "was cancelled - please book another slot.")
    if enabled("waitlist"):
        db.execute("DELETE FROM waitlist_entry WHERE faculty_id = ? AND date = ?", (faculty_id, date_str))
    db.commit()
    return len(affected)


def unblock_date(db, faculty_id, block_id):
    db.execute("DELETE FROM blocked_date WHERE id = ? AND faculty_id = ?", (block_id, faculty_id))
    db.commit()


# --------------------------------------------------------------------------- waitlist (Sprint 3)
def join_waitlist(db, student_id, faculty_id, date_str, start, reason):
    reason = clean_reason(reason)
    window, _ = find_slot(db, faculty_id, date_str, start)
    if window is None or parse_dt(date_str, start) <= now():
        raise BookingError("This slot is not available for the waitlist.")
    holder = db.execute(
        "SELECT student_id FROM appointment WHERE faculty_id = ? AND date = ? AND start_time = ? "
        "AND status IN ('pending','confirmed')", (faculty_id, date_str, start)).fetchone()
    if holder is None:
        raise BookingError("This slot is free - you can book it directly.")
    if holder["student_id"] == student_id:
        raise BookingError("You already hold this slot.")
    try:
        db.execute("INSERT INTO waitlist_entry (faculty_id, student_id, date, start_time, reason, created_at) "
                   "VALUES (?, ?, ?, ?, ?, ?)", (faculty_id, student_id, date_str, start, reason, stamp()))
    except sqlite3.IntegrityError:
        raise BookingError("You are already on the waitlist for this slot.")
    position = db.execute("SELECT COUNT(*) FROM waitlist_entry WHERE faculty_id = ? AND date = ? AND start_time = ?",
                          (faculty_id, date_str, start)).fetchone()[0]
    db.commit()
    return position


def leave_waitlist(db, student_id, entry_id):
    db.execute("DELETE FROM waitlist_entry WHERE id = ? AND student_id = ?", (entry_id, student_id))
    db.commit()


def release_slot(db, faculty_id, date_str, start):
    """A slot became free: give it to the first student on the waitlist (FIFO)."""
    if not enabled("waitlist"):
        return None
    entries = db.execute(
        "SELECT * FROM waitlist_entry WHERE faculty_id = ? AND date = ? AND start_time = ? ORDER BY created_at, id",
        (faculty_id, date_str, start)).fetchall()
    for e in entries:
        db.execute("DELETE FROM waitlist_entry WHERE id = ?", (e["id"],))
        try:
            appt_id = book(db, e["student_id"], faculty_id, date_str, start, e["reason"], commit=False)
        except BookingError:
            continue  # this student can no longer take it (e.g. clash) - try the next one
        notify(db, e["student_id"], "waitlist_promoted",
               f"Good news! A slot on {date_str} {start} became free and was booked for you from the waitlist.")
        return appt_id
    return None


# --------------------------------------------------------------------------- search
def search_faculty(db, q="", department_id="", course_id=""):
    sql = ("SELECT DISTINCT u.id, u.full_name, u.email, d.name AS department, p.title, p.office "
           "FROM user u LEFT JOIN department d ON d.id = u.department_id "
           "LEFT JOIN faculty_profile p ON p.user_id = u.id "
           "LEFT JOIN faculty_course fc ON fc.faculty_id = u.id LEFT JOIN course c ON c.id = fc.course_id "
           "WHERE u.role = 'faculty' AND u.is_active = 1")
    params = []
    q = (q or "").strip()[:60]
    if q:
        sql += " AND (u.full_name LIKE ? OR c.code LIKE ? OR c.title LIKE ?)"
        like = f"%{q}%"
        params += [like, like, like]
    if department_id:
        sql += " AND u.department_id = ?"
        params.append(department_id)
    if course_id:
        sql += " AND fc.course_id = ?"
        params.append(course_id)
    sql += " ORDER BY u.full_name"
    rows = db.execute(sql, params).fetchall()
    out = []
    for r in rows:
        courses = [c["code"] for c in db.execute(
            "SELECT c.code FROM course c JOIN faculty_course fc ON fc.course_id = c.id WHERE fc.faculty_id = ? "
            "ORDER BY c.code", (r["id"],))]
        out.append({**dict(r), "courses": courses})
    return out


# --------------------------------------------------------------------------- reports (Sprint 3)
def usage_report(db, date_from=None, date_to=None):
    date_from = date_from or "0000-01-01"
    date_to = date_to or "9999-12-31"
    rows = db.execute(
        "SELECT f.id, f.full_name, "
        "SUM(a.status IS NOT NULL) AS total, "
        "SUM(a.status = 'completed') AS completed, SUM(a.status = 'no_show') AS no_show, "
        "SUM(a.status = 'cancelled') AS cancelled, SUM(a.status IN ('pending','confirmed')) AS upcoming "
        "FROM user f LEFT JOIN appointment a ON a.faculty_id = f.id AND a.date BETWEEN ? AND ? "
        "WHERE f.role = 'faculty' GROUP BY f.id ORDER BY total DESC", (date_from, date_to)).fetchall()
    per_faculty = []
    for r in rows:
        held = (r["completed"] or 0) + (r["no_show"] or 0)
        rate = round(100.0 * (r["no_show"] or 0) / held, 1) if held else 0.0
        per_faculty.append({**dict(r), "no_show_rate": rate})
    by_weekday = defaultdict(int)
    for r in db.execute("SELECT date FROM appointment WHERE status NOT IN ('declined') AND date BETWEEN ? AND ?",
                        (date_from, date_to)):
        by_weekday[WEEKDAYS[date_cls.fromisoformat(r["date"]).weekday()]] += 1
    by_course = db.execute(
        "SELECT COALESCE(c.code, 'General') AS code, COUNT(*) AS n FROM appointment a "
        "LEFT JOIN course c ON c.id = a.course_id WHERE a.date BETWEEN ? AND ? GROUP BY code ORDER BY n DESC",
        (date_from, date_to)).fetchall()
    totals = {
        "total": sum(f["total"] or 0 for f in per_faculty),
        "completed": sum(f["completed"] or 0 for f in per_faculty),
        "no_show": sum(f["no_show"] or 0 for f in per_faculty),
        "cancelled": sum(f["cancelled"] or 0 for f in per_faculty),
    }
    held = totals["completed"] + totals["no_show"]
    totals["no_show_rate"] = round(100.0 * totals["no_show"] / held, 1) if held else 0.0
    order = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday"]
    return {"per_faculty": per_faculty, "totals": totals,
            "by_weekday": [(d, by_weekday.get(d, 0)) for d in order],
            "by_course": [dict(r) for r in by_course]}


# --------------------------------------------------------------------------- calendar export (Sprint 3)
def _ics_escape(text):
    return (text or "").replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def to_ics(appt):
    start = parse_dt(appt["date"], appt["start_time"])
    end = parse_dt(appt["date"], appt["end_time"])
    fmt = "%Y%m%dT%H%M%S"
    lines = [
        "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//UQU CS3809//Mawid//EN", "CALSCALE:GREGORIAN",
        "BEGIN:VEVENT",
        f"UID:mawid-{appt['id']}@uqu.edu.sa",
        f"DTSTAMP:{now().strftime(fmt)}",
        f"DTSTART;TZID=Asia/Riyadh:{start.strftime(fmt)}",
        f"DTEND;TZID=Asia/Riyadh:{end.strftime(fmt)}",
        f"SUMMARY:{_ics_escape('Office hours with ' + appt['faculty_name'])}",
        f"LOCATION:{_ics_escape(appt['location'])}",
        f"DESCRIPTION:{_ics_escape(appt['reason'])}",
        "BEGIN:VALARM", "TRIGGER:-PT30M", "ACTION:DISPLAY", "DESCRIPTION:Office-hours reminder", "END:VALARM",
        "END:VEVENT", "END:VCALENDAR",
    ]
    return "\r\n".join(lines) + "\r\n"
