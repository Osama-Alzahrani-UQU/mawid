"""Issue-7 notifications, Issue-8 block dates, Issue-9 waitlist, Issue-10 admin, Issue-11 reports, Issue-14 ICS,
plus the incremental-delivery switch (Sprint 1 build)."""
import io

import pytest

from mawid import create_app
from mawid import services as svc
from mawid.db import get_db, init_db

from conftest import NEXT_SUNDAY, NOW, SAEED, login, user_id


def test_student_is_notified_in_app_and_by_email_when_confirmed(app, db):
    sid = user_id(app, "Example01")
    with app.app_context():
        appt = svc.book(db, sid, SAEED, NEXT_SUNDAY, "10:00", "Notify me")
        svc.faculty_action(db, appt, SAEED, "confirm")
        msgs = [r["message"] for r in db.execute("SELECT message FROM notification WHERE user_id = ?", (sid,))]
        assert any("confirmed your appointment" in m for m in msgs)
        assert db.execute("SELECT COUNT(*) FROM email_outbox WHERE to_email = 'example01@example.edu'"
                          ).fetchone()[0] >= 2


def test_blocking_a_date_cancels_bookings_and_hides_slots(app, db):
    sid = user_id(app, "Example01")
    with app.app_context():
        appt = svc.book(db, sid, SAEED, NEXT_SUNDAY, "10:00", "Will be cancelled")
        n = svc.block_date(db, SAEED, NEXT_SUNDAY, "Conference")
        assert n == 1
        assert svc.get_appointment(db, appt)["status"] == "cancelled"
        assert all(d["date"] != NEXT_SUNDAY for d in svc.generate_slots(db, SAEED))
        note = db.execute("SELECT message FROM notification WHERE user_id = ? ORDER BY id DESC", (sid,)).fetchone()
        assert "Conference" in note["message"]
        with pytest.raises(svc.BookingError):
            svc.book(db, sid, SAEED, NEXT_SUNDAY, "10:15", "Blocked day")


def test_waitlist_promotes_first_student_when_slot_is_freed(app, db):
    a, b, c = (user_id(app, u) for u in ("Example01", "Example04", "Example05"))
    with app.app_context():
        appt = svc.book(db, a, SAEED, NEXT_SUNDAY, "10:00", "Original booking")
        assert svc.join_waitlist(db, b, SAEED, NEXT_SUNDAY, "10:00", "Waiting first") == 1
        assert svc.join_waitlist(db, c, SAEED, NEXT_SUNDAY, "10:00", "Waiting second") == 2
        with pytest.raises(svc.BookingError, match="already"):
            svc.join_waitlist(db, b, SAEED, NEXT_SUNDAY, "10:00", "Duplicate")
        svc.cancel_by_student(db, appt, a)
        holder = db.execute("SELECT student_id, status FROM appointment WHERE faculty_id = ? AND date = ? AND "
                            "start_time = '10:00' AND status IN ('pending','confirmed')",
                            (SAEED, NEXT_SUNDAY)).fetchone()
        assert holder["student_id"] == b
        assert db.execute("SELECT COUNT(*) FROM waitlist_entry").fetchone()[0] == 1
        msg = db.execute("SELECT message FROM notification WHERE user_id = ? ORDER BY id DESC", (b,)).fetchone()
        assert "waitlist" in msg["message"]


def test_waitlist_rejects_free_slot(app, db):
    sid = user_id(app, "Example01")
    with app.app_context(), pytest.raises(svc.BookingError, match="free"):
        svc.join_waitlist(db, sid, SAEED, NEXT_SUNDAY, "11:45", "Free slot")


def test_admin_creates_and_deactivates_user(client, app):
    login(client, "Example10")
    client.post("/admin/users", data={"university_id": "Example99", "full_name": "New Student",
                                      "email": "example99@example.edu", "role": "student",
                                      "department": "Computer Science", "password": "Temp@1234"})
    new_id = user_id(app, "Example99")
    client.post(f"/admin/users/{new_id}/toggle")
    client.post("/logout")
    r = login(client, "Example99", "Temp@1234")
    assert r.status_code == 401 and b"deactivated" in r.data


def test_admin_csv_import_reports_bad_rows(client, app):
    login(client, "Example10")
    csv_data = ("university_id,full_name,email,role,department\n"
                "Example11,Saud Al-Amri,example11@example.edu,student,Computer Science\n"
                "Example12,Bad Email,not-an-email,student,Computer Science\n"
                "Example14,Dr. Nasser Al-Saedi,example14@example.edu,faculty,Software Engineering\n")
    r = client.post("/admin/import", data={"kind": "users", "file": (io.BytesIO(csv_data.encode()), "users.csv")},
                    content_type="multipart/form-data")
    assert b"2 record(s) created, 1 skipped" in r.data and b"Line 3" in r.data
    with app.app_context():
        assert get_db().execute("SELECT COUNT(*) FROM faculty_profile p JOIN user u ON u.id = p.user_id "
                                "WHERE u.university_id = 'Example14'").fetchone()[0] == 1


def test_usage_report_calculates_no_show_rate(app, db):
    with app.app_context():
        rep = svc.usage_report(db)
    t = rep["totals"]
    assert t["total"] > 0
    assert t["no_show_rate"] == round(100.0 * t["no_show"] / (t["completed"] + t["no_show"]), 1)


def test_reports_page_is_admin_only(client):
    login(client, "Example06")
    assert client.get("/admin/reports").status_code == 403


def test_ics_export_contains_event(client, app):
    login(client, "Example01")
    client.post("/student/book", data={"faculty_id": SAEED, "date": NEXT_SUNDAY, "start": "10:00",
                                       "reason": "Calendar export"})
    with app.app_context():
        appt_id = get_db().execute("SELECT id FROM appointment WHERE reason = 'Calendar export'").fetchone()["id"]
    r = client.get(f"/student/appointments/{appt_id}/calendar.ics")
    assert r.mimetype == "text/calendar"
    body = r.data.decode()
    assert "BEGIN:VEVENT" in body and "DTSTART;TZID=Asia/Riyadh:20261108T100000" in body


def test_sprint1_build_hides_later_features(tmp_path):
    app = create_app({"TESTING": True, "DATABASE": str(tmp_path / "s1.sqlite"), "SPRINT": 1, "NOW": NOW,
                      "SECRET_KEY": "t"})
    with app.app_context():
        init_db()
        db = get_db()
        sid = db.execute("SELECT id FROM user WHERE university_id = 'Example01'").fetchone()["id"]
        appt = svc.book(db, sid, SAEED, NEXT_SUNDAY, "10:00", "Sprint 1 booking")
        assert svc.get_appointment(db, appt)["status"] == "confirmed"   # no approval step in Sprint 1
        assert db.execute("SELECT COUNT(*) FROM notification").fetchone()[0] == 0
    c = app.test_client()
    c.post("/login", data={"university_id": "Example01", "password": "Mawid@2026"})
    assert c.get("/notifications").status_code == 404
    assert c.post(f"/student/appointments/{appt}/cancel").status_code == 404
