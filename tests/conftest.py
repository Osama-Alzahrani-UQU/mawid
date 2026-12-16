import os
import sys

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from mawid import create_app  # noqa: E402
from mawid.db import get_db, init_db  # noqa: E402

# Tuesday 3 Nov 2026, 08:30 - Dr. Saeed (Example06, id 1) has office hours Tue 10:00-11:00 and Sun 10:00-12:00.
NOW = "2026-11-03T08:30:00"
PASSWORD = "Mawid@2026"
SAEED = 1          # faculty, manual approval
MAJED = 3          # faculty, auto-confirm
NEXT_SUNDAY = "2026-11-08"


@pytest.fixture
def app(tmp_path):
    app = create_app({"TESTING": True, "DATABASE": str(tmp_path / "test.sqlite"), "SPRINT": 3,
                      "NOW": NOW, "CSRF_ENABLED": False, "SECRET_KEY": "test"})
    with app.app_context():
        init_db(seed=True)
    return app


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def db(app):
    with app.app_context():
        yield get_db()


def login(client, uid, password=PASSWORD):
    return client.post("/login", data={"university_id": uid, "password": password})


def user_id(app, uid):
    with app.app_context():
        return get_db().execute("SELECT id FROM user WHERE university_id = ?", (uid,)).fetchone()["id"]
