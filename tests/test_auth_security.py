"""Issue-1 (login) and Issue-13 (security hardening) + OWASP-style checks."""
from mawid import create_app
from mawid.db import get_db, init_db

from conftest import NOW, login


def test_login_redirects_each_role_to_its_portal(client):
    assert login(client, "Example01").headers["Location"].endswith("/student/")
    client.post("/logout")
    assert login(client, "example01").headers["Location"].endswith("/student/")
    client.post("/logout")
    assert login(client, "Example06").headers["Location"].endswith("/faculty/")
    client.post("/logout")
    assert login(client, "Example10").headers["Location"].endswith("/admin/")


def test_wrong_password_is_rejected_with_generic_message(client):
    r = login(client, "Example01", "wrong")
    assert r.status_code == 401
    assert b"Invalid university ID or password" in r.data


def test_passwords_are_stored_hashed(db):
    row = db.execute("SELECT password_hash FROM user WHERE university_id = 'Example01'").fetchone()
    assert "Mawid@2026" not in row["password_hash"]
    assert row["password_hash"].startswith(("scrypt:", "pbkdf2:"))


def test_account_locks_after_five_failed_attempts(client, app):
    for _ in range(5):
        login(client, "Example01", "bad-password")
    r = login(client, "Example01")              # correct password, but locked
    assert b"locked until" in r.data
    app.config["NOW"] = "2026-11-03T08:50:00"   # 20 minutes later -> lock expired
    assert login(client, "Example01").status_code == 302


def test_student_cannot_open_faculty_or_admin_pages(client):
    login(client, "Example01")
    assert client.get("/faculty/").status_code == 403
    assert client.get("/admin/users").status_code == 403


def test_anonymous_user_is_redirected_to_login(client):
    r = client.get("/student/appointments")
    assert r.status_code == 302 and "/login" in r.headers["Location"]


def test_idle_session_expires_after_30_minutes(client, app):
    login(client, "Example01")
    assert client.get("/student/").status_code == 200
    app.config["NOW"] = "2026-11-03T09:05:00"
    r = client.get("/student/")
    assert r.status_code == 302 and "/login" in r.headers["Location"]


def test_post_without_csrf_token_is_rejected(tmp_path):
    app = create_app({"TESTING": True, "DATABASE": str(tmp_path / "c.sqlite"), "NOW": NOW, "SECRET_KEY": "t"})
    with app.app_context():
        init_db()
    c = app.test_client()
    r = c.post("/login", data={"university_id": "Example01", "password": "Mawid@2026"})
    assert r.status_code == 400


def test_sql_injection_in_search_is_harmless(client, db):
    login(client, "Example01")
    r = client.get("/student/search", query_string={"q": "' OR 1=1; DROP TABLE user; --"})
    assert r.status_code == 200 and b"0 result(s)" in r.data
    assert db.execute("SELECT COUNT(*) FROM user").fetchone()[0] > 0


def test_user_input_is_html_escaped(client):
    login(client, "Example01")
    client.post("/student/book", data={"faculty_id": 1, "date": "2026-11-08", "start": "10:00",
                                       "reason": "<script>alert(1)</script> help"})
    r = client.get("/student/appointments")
    assert b"<script>alert(1)</script>" not in r.data
    assert b"&lt;script&gt;" in r.data


def test_security_headers_present(client):
    r = client.get("/login")
    assert r.headers["X-Frame-Options"] == "DENY"
    assert "default-src 'self'" in r.headers["Content-Security-Policy"]


def test_open_redirect_is_blocked(client):
    r = client.post("/login?next=//evil.example.com", data={"university_id": "Example01", "password": "Mawid@2026"})
    assert r.headers["Location"].endswith("/student/")
