-- Mawid database schema (SQLite). Relational model chosen because the data is
-- highly structured and the core rule (no double booking) is enforced by
-- constraints and transactions.
PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS email_outbox;
DROP TABLE IF EXISTS notification;
DROP TABLE IF EXISTS waitlist_entry;
DROP TABLE IF EXISTS appointment;
DROP TABLE IF EXISTS blocked_date;
DROP TABLE IF EXISTS availability;
DROP TABLE IF EXISTS faculty_course;
DROP TABLE IF EXISTS course;
DROP TABLE IF EXISTS faculty_profile;
DROP TABLE IF EXISTS user;
DROP TABLE IF EXISTS department;

CREATE TABLE department (
    id      INTEGER PRIMARY KEY,
    name    TEXT NOT NULL UNIQUE
);

CREATE TABLE user (
    id              INTEGER PRIMARY KEY,
    university_id   TEXT NOT NULL UNIQUE,
    full_name       TEXT NOT NULL,
    email           TEXT NOT NULL UNIQUE,
    role            TEXT NOT NULL CHECK (role IN ('student', 'faculty', 'admin')),
    department_id   INTEGER REFERENCES department(id),
    password_hash   TEXT NOT NULL,
    is_active       INTEGER NOT NULL DEFAULT 1,
    failed_attempts INTEGER NOT NULL DEFAULT 0,
    locked_until    TEXT,
    created_at      TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE faculty_profile (
    user_id      INTEGER PRIMARY KEY REFERENCES user(id) ON DELETE CASCADE,
    title        TEXT,
    office       TEXT,
    auto_confirm INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE course (
    id            INTEGER PRIMARY KEY,
    code          TEXT NOT NULL UNIQUE,
    title         TEXT NOT NULL,
    department_id INTEGER REFERENCES department(id)
);

CREATE TABLE faculty_course (
    faculty_id INTEGER NOT NULL REFERENCES user(id) ON DELETE CASCADE,
    course_id  INTEGER NOT NULL REFERENCES course(id) ON DELETE CASCADE,
    PRIMARY KEY (faculty_id, course_id)
);

-- Weekly recurring office-hour windows; concrete slots are generated from them.
CREATE TABLE availability (
    id           INTEGER PRIMARY KEY,
    faculty_id   INTEGER NOT NULL REFERENCES user(id) ON DELETE CASCADE,
    weekday      INTEGER NOT NULL CHECK (weekday BETWEEN 0 AND 6),  -- 0 = Monday
    start_time   TEXT NOT NULL,
    end_time     TEXT NOT NULL,
    slot_minutes INTEGER NOT NULL DEFAULT 15 CHECK (slot_minutes BETWEEN 5 AND 120),
    location     TEXT,
    CHECK (start_time < end_time)
);

CREATE TABLE blocked_date (
    id         INTEGER PRIMARY KEY,
    faculty_id INTEGER NOT NULL REFERENCES user(id) ON DELETE CASCADE,
    date       TEXT NOT NULL,
    reason     TEXT,
    UNIQUE (faculty_id, date)
);

CREATE TABLE appointment (
    id            INTEGER PRIMARY KEY,
    faculty_id    INTEGER NOT NULL REFERENCES user(id),
    student_id    INTEGER NOT NULL REFERENCES user(id),
    course_id     INTEGER REFERENCES course(id),
    date          TEXT NOT NULL,
    start_time    TEXT NOT NULL,
    end_time      TEXT NOT NULL,
    location      TEXT,
    reason        TEXT NOT NULL,
    status        TEXT NOT NULL CHECK (status IN
                  ('pending', 'confirmed', 'declined', 'cancelled', 'completed', 'no_show')),
    cancel_reason TEXT,
    created_at    TEXT NOT NULL,
    updated_at    TEXT NOT NULL
);
-- A slot can hold at most one *active* appointment (prevents double booking).
CREATE UNIQUE INDEX ux_active_slot ON appointment (faculty_id, date, start_time)
    WHERE status IN ('pending', 'confirmed');

CREATE TABLE waitlist_entry (
    id         INTEGER PRIMARY KEY,
    faculty_id INTEGER NOT NULL REFERENCES user(id) ON DELETE CASCADE,
    student_id INTEGER NOT NULL REFERENCES user(id) ON DELETE CASCADE,
    date       TEXT NOT NULL,
    start_time TEXT NOT NULL,
    reason     TEXT NOT NULL,
    created_at TEXT NOT NULL,
    UNIQUE (faculty_id, student_id, date, start_time)
);

CREATE TABLE notification (
    id         INTEGER PRIMARY KEY,
    user_id    INTEGER NOT NULL REFERENCES user(id) ON DELETE CASCADE,
    kind       TEXT NOT NULL,
    message    TEXT NOT NULL,
    is_read    INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);

-- Simulated e-mail channel (a real deployment would hand these to an SMTP relay).
CREATE TABLE email_outbox (
    id         INTEGER PRIMARY KEY,
    to_email   TEXT NOT NULL,
    subject    TEXT NOT NULL,
    body       TEXT NOT NULL,
    created_at TEXT NOT NULL
);
