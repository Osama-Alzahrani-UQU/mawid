"""Issue-2 search, Issue-3 availability, Issue-4 booking, Issue-5 cancel, Issue-6 agenda, Issue-12 approval."""
import pytest

from mawid import services as svc

from conftest import MAJED, NEXT_SUNDAY, SAEED, login, user_id


def test_search_by_name_course_code_and_department(client):
    login(client, "Example01")
    assert b"Dr. Saeed Al-Harbi" in client.get("/student/search?q=Saeed").data
    r = client.get("/student/search?q=CS3809")
    assert b"Dr. Saeed Al-Harbi" in r.data and b"Dr. Hani Al-Ghamdi" in r.data and b"2 result(s)" in r.data
    r = client.get("/student/search?department=2")
    assert b"Dr. Majed Al-Qurashi" in r.data and b"1 result(s)" in r.data


def test_slots_are_generated_from_weekly_availability(app, db):
    with app.app_context():
        days = svc.generate_slots(db, SAEED)
    first = days[0]
    assert first["date"] == "2026-11-03" and [s["start"] for s in first["slots"]] == ["10:00", "10:15", "10:30", "10:45"]
    sunday = next(d for d in days if d["date"] == NEXT_SUNDAY)
    assert len(sunday["slots"]) == 8            # 10:00-12:00 in 15-minute slots


def test_faculty_adds_availability_window_and_overlap_is_rejected(app, db):
    with app.app_context():
        svc.add_availability(db, SAEED, 2, "14:00", "15:00", 20, "Room 2.14")
        assert db.execute("SELECT COUNT(*) FROM availability WHERE faculty_id = ? AND weekday = 2",
                          (SAEED,)).fetchone()[0] == 1
        with pytest.raises(svc.BookingError, match="overlaps"):
            svc.add_availability(db, SAEED, 2, "14:30", "15:30", 15, "Room 2.14")
        with pytest.raises(svc.BookingError):
            svc.add_availability(db, SAEED, 2, "16:00", "15:00", 15, "x")


def test_student_books_free_slot_pending_until_faculty_confirms(app, db):
    sid = user_id(app, "Example01")
    with app.app_context():
        appt = svc.book(db, sid, SAEED, NEXT_SUNDAY, "10:00", "Discuss sprint backlog")
        assert svc.get_appointment(db, appt)["status"] == "pending"
        appt2 = svc.book(db, sid, MAJED, NEXT_SUNDAY, "13:30", "Database normalisation")
        assert svc.get_appointment(db, appt2)["status"] == "confirmed"      # auto-confirm faculty


def test_double_booking_is_prevented(app, db):
    a, b = user_id(app, "Example01"), user_id(app, "Example05")
    with app.app_context():
        svc.book(db, a, SAEED, NEXT_SUNDAY, "10:00", "First student")
        with pytest.raises(svc.BookingError):
            svc.book(db, b, SAEED, NEXT_SUNDAY, "10:00", "Second student")


@pytest.mark.parametrize("date,start,reason,msg", [
    ("2026-11-02", "10:00", "Valid reason", "not one of"),        # Monday: no window
    ("2026-11-03", "10:00", "Hi", "at least 5"),                    # reason too short
    (NEXT_SUNDAY, "10:07", "Valid reason", "not one of"),           # misaligned time
    ("2026-12-20", "10:00", "Valid reason", "14 days"),             # outside booking window
])
def test_invalid_bookings_are_rejected(app, db, date, start, reason, msg):
    sid = user_id(app, "Example01")
    with app.app_context(), pytest.raises(svc.BookingError, match=msg):
        svc.book(db, sid, SAEED, date, start, reason)


def test_cannot_book_in_the_past(app, db):
    sid = user_id(app, "Example01")
    app.config["NOW"] = "2026-11-03T10:20:00"
    with app.app_context(), pytest.raises(svc.BookingError):
        svc.book(db, sid, SAEED, "2026-11-03", "10:00", "Too late")


def test_student_cannot_hold_two_overlapping_appointments(app, db):
    sid = user_id(app, "Example01")
    with app.app_context():
        svc.book(db, sid, SAEED, NEXT_SUNDAY, "10:00", "First")
        with pytest.raises(svc.BookingError, match="this faculty member on this day"):
            svc.book(db, sid, SAEED, NEXT_SUNDAY, "10:15", "Second on same day")
        # Dr. Majed's Sunday window is 13:00-14:00, so a clash needs an overlapping time: create one.
        svc.add_availability(db, 4, 6, "10:00", "10:30", 15, "Room 4.11")
        with pytest.raises(svc.BookingError, match="another appointment at this time"):
            svc.book(db, sid, 4, NEXT_SUNDAY, "10:00", "Overlaps the first one")


def test_cancel_respects_two_hour_cutoff(app, db):
    sid = user_id(app, "Example01")
    with app.app_context():
        today = svc.book(db, sid, SAEED, "2026-11-03", "10:00", "Starts in 90 minutes")
        with pytest.raises(svc.BookingError, match="2 hours"):
            svc.cancel_by_student(db, today, sid)
        later = svc.book(db, sid, SAEED, NEXT_SUNDAY, "11:00", "Next week")
        svc.cancel_by_student(db, later, sid)
        assert svc.get_appointment(db, later)["status"] == "cancelled"
        # slot is free again
        assert svc.book(db, user_id(app, "Example05"), SAEED, NEXT_SUNDAY, "11:00", "Freed slot") > 0


def test_student_cannot_cancel_someone_elses_appointment(app, db):
    a, b = user_id(app, "Example01"), user_id(app, "Example05")
    with app.app_context():
        appt = svc.book(db, a, SAEED, NEXT_SUNDAY, "10:00", "My own booking")
        with pytest.raises(svc.BookingError, match="not found"):
            svc.cancel_by_student(db, appt, b)


def test_faculty_confirm_decline_and_no_show_rules(app, db):
    sid = user_id(app, "Example01")
    with app.app_context():
        appt = svc.book(db, sid, SAEED, NEXT_SUNDAY, "10:00", "Approval flow")
        svc.faculty_action(db, appt, SAEED, "confirm")
        assert svc.get_appointment(db, appt)["status"] == "confirmed"
        with pytest.raises(svc.BookingError, match="after its start"):
            svc.faculty_action(db, appt, SAEED, "no_show")
        with pytest.raises(svc.BookingError, match="not found"):
            svc.faculty_action(db, appt, MAJED, "decline")         # other faculty
        app.config["NOW"] = "2026-11-08T10:20:00"
        svc.faculty_action(db, appt, SAEED, "no_show")
        assert svc.get_appointment(db, appt)["status"] == "no_show"


def test_faculty_agenda_shows_todays_appointments(client):
    login(client, "Example06")
    r = client.get("/faculty/")
    assert b"Abdullah Al-Malki" in r.data and b"Turki Al-Zahrani" in r.data
    assert b"Questions about the ER diagram" in r.data


def test_booking_through_the_web_form(client):
    login(client, "Example01")
    r = client.post("/student/book", data={"faculty_id": SAEED, "date": NEXT_SUNDAY, "start": "10:30",
                                           "reason": "Feedback on mockups"})
    assert r.status_code == 302
    assert b"Feedback on mockups" in client.get("/student/appointments").data
