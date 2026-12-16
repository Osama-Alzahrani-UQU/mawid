"""Single source of 'current time' so demos and tests are reproducible."""
from datetime import datetime

from flask import current_app

WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def now():
    fixed = current_app.config.get("NOW")
    if fixed:
        return datetime.fromisoformat(fixed)
    return datetime.now().replace(microsecond=0)


def stamp():
    return now().isoformat(sep=" ")


def parse_dt(date_str, time_str):
    return datetime.fromisoformat(f"{date_str} {time_str}")
