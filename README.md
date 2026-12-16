# Mawid (موعد) – Office-Hours Booking Prototype

CS3809 Software Systems Implementation – Umm Al-Qura University, first semester 1448 AH.

Mawid lets **students** find a faculty member (by name, course or department), see the real
office-hour slots and book one with a reason; **faculty** publish weekly office hours, approve
requests, block unavailable dates and record no-shows; the **department coordinator (admin)**
manages accounts/courses and reads usage reports.

## Run it

### Option 1: GitHub Pages (Static Interactive Demo)

The `docs/` folder contains a standalone browser demo (powered by `localStorage`) with light/dark mode toggle and full Student, Faculty, and Admin portals:

1. In your GitHub repository, open **Settings → Pages**.
2. Under **Build and deployment**, set **Source** to **Deploy from a branch**.
3. Set **Branch** to `main` and folder to `/docs`, then click **Save**.
4. Open `https://osama-alzahrani-uqu.github.io/mawid/` after deployment completes.

### Option 2: Run the Flask + SQLite App Locally

```bash
pip install -r requirements.txt
python run.py                      # http://127.0.0.1:5000  (full Sprint 3 build, fresh demo data)
```

Run an earlier increment exactly as it was reviewed:

```bash
MAWID_SPRINT=1 python run.py       # PowerShell:  $env:MAWID_SPRINT=1; python run.py
```

Demo accounts (password `Mawid@2026`): student `Example01`, faculty `Example06`, admin `Example10`.

Copy `.env.example` to `.env` (optional) and set `MAWID_SECRET_KEY` before deploying to production.

## Tests

```bash
python -m pytest -q                # 38 unit / integration / security tests
```

## Structure (layered architecture)

| Layer | Files |
|---|---|
| Presentation | `mawid/templates/`, `mawid/static/style.css` |
| Web / application (routes, RBAC) | `routes_auth.py`, `routes_student.py`, `routes_faculty.py`, `routes_admin.py`, `routes_common.py`, `security.py` |
| Business logic | `services.py` (booking rules, waitlist, notifications, reports, iCalendar) |
| Data | `db.py`, `schema.sql` (SQLite) |
| Delivery plan | `features.py` – feature → sprint mapping |
| DevOps | `Dockerfile`, `wsgi.py`, `.github/workflows/ci.yml` |
