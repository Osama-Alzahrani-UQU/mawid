# Mawid (موعد) — Office-Hours Booking System

[![Live Website](https://img.shields.io/badge/%E2%96%B6%20Live%20Website-Open%20Online-0B5D63?style=for-the-badge)](https://osama-alzahrani-uqu.github.io/mawid/)
[![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](run.py)
[![Flask](https://img.shields.io/badge/Flask-3.0%2B-000000?style=for-the-badge&logo=flask&logoColor=white)](mawid/__init__.py)
[![SQLite](https://img.shields.io/badge/SQLite-Relational%20DB-003B57?style=for-the-badge&logo=sqlite&logoColor=white)](mawid/schema.sql)
[![Pytest](https://img.shields.io/badge/Tests-38%20Passing-1E7E4F?style=for-the-badge&logo=pytest&logoColor=white)](tests/)
[![License](https://img.shields.io/badge/License-Apache%202.0-B08D57?style=for-the-badge)](LICENSE)

> ### [Launch Live Interactive Website — Mawid (موعد)](https://osama-alzahrani-uqu.github.io/mawid/)
> Click the link above to run the full interactive Student, Faculty, and Admin portals directly in your browser — **no installation or setup required**.

**Mawid (موعد)** is a full-stack university office-hours booking and advising management system developed for **CS3809 – Software Systems Implementation** at **Umm Al-Qura University** using Agile (Scrum) across three sprints (14 user stories).

---

## Table of Contents

- [Overview](#overview)
- [Live Website & Demo Accounts](#live-website--demo-accounts)
- [Key Features](#key-features)
- [User Portals](#user-portals)
- [Architecture & Security](#architecture--security)
- [Project Structure](#project-structure)
- [Run Locally](#run-locally)
- [Automated Tests](#automated-tests)
- [Project Team](#project-team)

---

## Overview

In many university departments, office hours are posted on office doors or arranged over lengthy email threads, causing wasted trips, overcrowded hallways, and uncertainty for both students and instructors.

**Mawid** solves this by centralizing weekly office-hour schedules into a structured, role-based web platform:
- **Students** search instructors by name, course code, or department, view real-time available slots over a 14-day window, book appointments with a meeting reason, join waitlists, and export `.ics` calendar reminders.
- **Faculty** publish recurring weekly office hours, review and approve/decline booking requests (or enable auto-confirm), manage daily agendas, block unavailable dates, and record completed or no-show visits.
- **Department Coordinators (Admin)** manage accounts, import users and courses via CSV with line-by-line error reporting, assign courses to faculty, and monitor department-wide usage and no-show analytics.

The repository includes both the **Flask + SQLite** web application (`mawid/`) and a **zero-backend static interactive demo** (`docs/`) published on GitHub Pages.

---

## Live Website & Demo Accounts

- **Live GitHub Pages Website:** [https://osama-alzahrani-uqu.github.io/mawid/](https://osama-alzahrani-uqu.github.io/mawid/)

Use the one-click quick login buttons on the website or sign in with these demo credentials (password for all accounts: `Mawid@2026`):

| Role | University ID | Name | Portal Features |
| :--- | :--- | :--- | :--- |
| **Student** | `Example01` | Khalid Al-Shehri | Search faculty, book slots, join waitlist, cancel (`>= 2h`), export `.ics` |
| **Faculty** | `Example06` | Dr. Saeed Al-Harbi | Manage weekly windows, approve/decline requests, block dates, agenda |
| **Admin** | `Example10` | Eng. Yasser Al-Sulami | Manage users, CSV bulk import, assign courses, usage reports |

---

## Key Features

- **Animated Light & Dark Mode:** Persistent theme switcher (`theme.js`) featuring a circular View Transitions reveal, animated sun-to-moon SVG morph, and midnight aurora/starfield ambient effects.
- **Double-Booking Prevention:** Enforced at the database level with a partial unique index (`ux_active_slot`) and service-layer overlap validation.
- **FIFO Waitlist Auto-Promotion:** When an active booking is cancelled or declined, the next eligible student on the waitlist is promoted and notified automatically.
- **2-Hour Cancellation Policy:** Students can cancel upcoming meetings only at least 2 hours before start time.
- **Date Blocking & Bulk Notifications:** Blocking an unavailable date hides future slots, cancels affected bookings, and notifies all impacted students in-app and via outbox email records.
- **iCalendar Export (`.ics`):** Downloads calendar events with `Asia/Riyadh` timestamps and a 30-minute reminder (`VALARM`).
- **Incremental Sprint Delivery (`MAWID_SPRINT`):** Feature flags (`mawid/features.py`) allow running Sprint 1, Sprint 2, or Sprint 3 builds independently.

---

## User Portals

| Portal | Key Screens |
| :--- | :--- |
| **Student** | Dashboard, Find Faculty, Slot Picker (14 days), Booking Form, My Appointments & Waitlist |
| **Faculty** | Today's Agenda & Pending Requests, All Appointments, Weekly Office Hours, Unavailable Dates |
| **Admin** | Department Overview, User Accounts, Course Assignments, CSV Bulk Import, Usage & No-Show Reports |

---

## Architecture & Security

Mawid follows a **layered architecture**:

1. **Presentation Layer:** Jinja2 HTML templates (`mawid/templates/`), responsive CSS & dark theme (`mawid/static/`), plus standalone static demo (`docs/`).
2. **Application & RBAC Layer:** Blueprint routes (`routes_auth.py`, `routes_student.py`, `routes_faculty.py`, `routes_admin.py`, `routes_common.py`) and request guards (`security.py`).
3. **Business Logic Layer:** Pure booking rules, waitlist promotion, reports, notifications, and `.ics` generation (`services.py`).
4. **Data Layer:** SQLite connection management and schema constraints (`db.py`, `schema.sql`).

**Security Controls Implemented:**
- Salted password hashing (`scrypt` / `pbkdf2` via Werkzeug)
- CSRF token verification on state-changing `POST` requests
- Account lockout for 15 minutes after 5 failed login attempts
- 30-minute idle session expiration and session fixation protection
- Strict role-based authorization (`@role_required`) and HTTP security headers (`X-Frame-Options`, `Content-Security-Policy`, `X-Content-Type-Options`)
- Parameterized SQL queries and HTML auto-escaping

---

## Project Structure

```text
mawid/
├── .github/workflows/ci.yml    # Automated pytest + Docker CI pipeline
├── docs/                       # Static GitHub Pages interactive demo
│   ├── index.html
│   ├── app.js
│   ├── style.css
│   ├── theme.js
│   └── .nojekyll
├── mawid/                      # Flask + SQLite web application
│   ├── __init__.py             # App factory and configuration
│   ├── clock.py                # Deterministic clock support
│   ├── db.py                   # SQLite setup & demo seeding
│   ├── features.py             # Sprint feature flags
│   ├── routes_auth.py          # Login / logout & lockout
│   ├── routes_student.py       # Student portal routes
│   ├── routes_faculty.py       # Faculty portal routes
│   ├── routes_admin.py         # Admin portal & CSV import
│   ├── routes_common.py        # Notifications & error handlers
│   ├── schema.sql              # Relational schema & constraints
│   ├── security.py             # RBAC, CSRF, idle timeout, headers
│   ├── services.py             # Core booking, waitlist, ICS, reports
│   ├── static/                 # Stylesheets & theme toggle script
│   └── templates/              # Jinja2 views per portal
├── sample_data/users_import.csv
├── tests/                      # 38 unit, integration & security tests
├── Dockerfile
├── render.yaml
├── requirements.txt
├── run.py
└── wsgi.py
```

---

## Run Locally

### Option 1: Open the Live Website (Recommended)

Visit **[https://osama-alzahrani-uqu.github.io/mawid/](https://osama-alzahrani-uqu.github.io/mawid/)** in any browser.

### Option 2: Run the Flask + SQLite App Locally

```bash
git clone https://github.com/Osama-Alzahrani-UQU/mawid.git
cd mawid
pip install -r requirements.txt
python run.py
```

Then open `http://127.0.0.1:5000`.

To run an earlier sprint increment:

```bash
MAWID_SPRINT=1 python run.py       # PowerShell: $env:MAWID_SPRINT=1; python run.py
```

### Option 3: Run with Docker

```bash
docker build -t mawid .
docker run -p 8000:8000 -e MAWID_SECRET_KEY=change-me -v mawid-data:/data mawid
```

---

## Automated Tests

Run the full test suite (38 unit, integration, and OWASP-style security tests):

```bash
python -m pytest -q
```

---

## Project Team

| Member | Role | Focus |
| :--- | :--- | :--- |
| **أسامه أحمد الزهراني** | Team Leader / Scrum Master | Sprint planning, integration & GitHub management |
| **احمد عبدالله الغامدي** | Product Owner | Personas, scenarios & user stories |
| **محمد عبدالمجيد السبيل** | Back-end Developer | Booking rules & waitlist logic |
| **ريان خالد الغامدي** | Front-end Developer | Student and admin pages |
| **فراس عبدالعزيز أحمد** | Database Designer | Relational schema & ER diagram |
| **عبدالرحمن سعيد الزهراني** | UI/UX Designer | Screen designs and faculty pages |
| **فراس خالد الجعيد** | Tester (QA) | Test cases & verification |
| **محمد رمزي كمفر** | Security & DevOps | Login hardening, CSV validation & deployment |
| **عمر عبداللطيف الزهراني** | Documentation | Diagrams, calendar export & sprint reports |
