"""Feature flags = the incremental delivery plan.

Each feature is mapped to the sprint in which its user story was completed.
Running the app with MAWID_SPRINT=1 shows exactly the Sprint 1 increment.
"""
from functools import wraps

from flask import abort, current_app

FEATURES = {
    # Sprint 1 increment
    "login": 1,           # Issue-1
    "search": 1,          # Issue-2
    "availability": 1,    # Issue-3
    "booking": 1,         # Issue-4
    "faculty_agenda": 1,  # Issue-6
    # Sprint 2 increment
    "cancel": 2,          # Issue-5 (pushed from Sprint 1)
    "approval": 2,        # Issue-12
    "notifications": 2,   # Issue-7
    "block_dates": 2,     # Issue-8
    "hardening": 2,       # Issue-13 (lockout, idle timeout, CSRF)
    # Sprint 3 increment
    "waitlist": 3,        # Issue-9 (pushed from Sprint 2)
    "admin": 3,           # Issue-10
    "reports": 3,         # Issue-11
    "ics": 3,             # Issue-14
}


def enabled(name):
    return current_app.config["SPRINT"] >= FEATURES[name]


def requires_feature(name):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if not enabled(name):
                abort(404)
            return view(*args, **kwargs)
        return wrapped
    return decorator
