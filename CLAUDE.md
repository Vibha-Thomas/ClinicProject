# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

SmileCare Dental Clinic — a Flask web application for managing patients, visits, prescriptions, appointments, income/expenses, and reports. Tailored for Indian dental clinics (INR currency, Indian tax slabs).

## Common Commands

```bash
# Setup
source venv/Scripts/activate        # Windows/Git Bash
pip install -r requirements.txt
cp .env.example .env                 # then set SECRET_KEY

# First-time DB init (creates tables + admin user)
python init_db.py

# Run dev server (http://localhost:5000)
python run.py

# DB migrations (after model changes)
flask db migrate -m "describe change"
flask db upgrade

# Docker
docker-compose up -d --build
docker-compose exec web python init_db.py
```

There are no automated tests in this codebase.

## Architecture

### App Factory (`app/__init__.py`)
`create_app()` initializes extensions (SQLAlchemy, Flask-Login, Flask-WTF CSRF, Flask-Migrate), registers all 14 blueprints, injects clinic metadata into all templates via `@app.context_processor`, and seeds a default doctor on startup.

### Blueprint → URL Prefix Mapping
| Blueprint file | URL prefix |
|---|---|
| `routes/auth.py` | `/auth` |
| `routes/dashboard.py` | `/clinic` |
| `routes/patients.py` | `/clinic/patients` |
| `routes/visits.py` | `/clinic/visits` |
| `routes/appointments.py` | `/clinic/appointments` |
| `routes/income.py` | `/clinic/income` |
| `routes/expenses.py` | `/clinic/expenses` |
| `routes/treatments.py` | `/clinic/treatments` |
| `routes/doctors.py` | `/clinic/doctors` |
| `routes/reports.py` | `/clinic/reports` |
| `routes/tax.py` | `/clinic/tax` |
| `routes/files.py` | `/clinic/files` |
| `routes/backup.py` | `/clinic/backup` |
| `routes/ai_assistant.py` | `/clinic/ai` |

Root `/` redirects to `/clinic/` (dashboard). All `/clinic/*` routes require login via `@login_required`.

### Models (`app/models/`)
Each model has its own file. Key relationships:
- `Patient` → many `Visit`, `Income`, `Appointment`
- `Visit` → many `Prescription`, `FileUpload`, one `Income`
- `Visit` → belongs to `Patient`, `Doctor`, `Treatment`

Auto-generated IDs follow patterns: patients `P0001`, visits `V0001`, files `F00001` — generated via class methods that query the DB for the latest record.

### Services (`app/services/`)
- **`backup_service.py`**: SQLite gzip copy or PostgreSQL `pg_dump`. APScheduler runs daily at 2 AM. Keeps last 30 backups.
- **`ai_service.py`**: Gemini API for patient history summaries. Fully optional — check `is_ai_available()` before use.
- **`notification_service.py`**: WhatsApp (Twilio) + Email (SMTP) for appointment alerts. Best-effort — errors are logged, never raised.

### Templates
All templates use CDN-loaded **TailwindCSS**, **Alpine.js**, and **Chart.js** — no build step required. `clinic/base.html` provides the sidebar layout inherited by all protected pages.

### Configuration (`config.py`)
- `DevelopmentConfig`: SQLite (`clinic.db`)
- `ProductionConfig`: PostgreSQL via `DATABASE_URL` env var
- Clinic branding (name, doctor, phone, address) is configurable via env vars and injected into all templates automatically.

## Key Implementation Details

- **Tax logic** (`routes/tax.py`): Hard-coded Indian FY 2024-25 slabs (5%–30% + 4% cess). Cash income is excluded from tax by default; digital payments (UPI/Card/Bank Transfer) are always taxable.
- **File uploads**: Stored at `uploads/patients/{patient_id}/` with UUID-based filenames. 32 MB limit. Allowed types: PNG, JPG, JPEG, GIF, PDF, DCM, BMP, TIFF, WebP.
- **Backups**: Stored at `backups/` as `.gz` archives. Download endpoint validates path with `resolve().relative_to()` to prevent traversal.
- **CSRF**: Flask-WTF protects all POST/PUT/DELETE. Forms must include `{{ form.hidden_tag() }}` or the manual CSRF token meta tag.
- **Database init vs migrations**: `init_db.py` is for first-time setup only. For schema changes in an existing DB, use `flask db migrate` + `flask db upgrade`.
