# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**Maruthi Dental Clinic** — a local desktop application for managing patients, visits, prescriptions, appointments, income/expenses, and reports. Built with Flask + SQLite. Runs as a Windows desktop EXE launched by double-clicking `MaruthiDentalClinic.exe`. Tailored for Indian dental clinics (INR currency, Indian tax slabs).

## Application Type

**This is NOT a web app.** It is a local desktop application:
- Flask runs on `http://127.0.0.1:5000` (localhost only)
- Database: SQLite (`clinic.db`) with WAL mode enabled
- No PostgreSQL, no Docker, no cloud deployment
- Entry point: `main.py` (desktop launcher) or `run.py` (development)

## Common Commands

```powershell
# Setup
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env

# First-time DB init (interactive)
python init_db.py

# First-time DB init (auto, no prompts — used by the EXE on first run)
python init_db.py --auto --config desktop

# Run as desktop app (browser opens automatically)
python main.py

# Run as dev server only
python run.py

# Build the Windows EXE
build_exe.bat
```

## Architecture

### Entry Points
| File | Purpose |
|------|---------|
| `main.py` | Desktop launcher: starts Flask + opens browser + system tray icon |
| `run.py` | Dev-only Werkzeug server |
| `init_db.py` | One-shot DB init (--auto flag skips prompts) |
| `build_exe.bat` | PyInstaller --onedir build script |

### App Factory (`app/__init__.py`)
`create_app()` initialises extensions (SQLAlchemy, Flask-Login, Flask-WTF CSRF, Flask-Migrate), enables **SQLite WAL mode via SQLAlchemy event listener**, registers all blueprints, seeds the default doctor, and starts the APScheduler backup job.

### Config Profiles (`config.py`)
| Profile | When used |
|---------|-----------|
| `development` | `python run.py` |
| `desktop` | `main.py` (EXE mode) — SQLite paths relative to EXE location |

`APP_BASE_DIR` env var controls where `clinic.db`, `uploads/`, `backups/`, and `logs/` live.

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
| `routes/admin.py` | `/clinic/admin` |

Root `/` redirects to `/clinic/` (dashboard). All `/clinic/*` routes require login via `@login_required`.

### Models (`app/models/`)
Each model has its own file. Key relationships:
- `Patient` → many `Visit`, `Income`, `Appointment`
- `Visit` → many `Prescription`, `FileUpload`, one `Income`
- `Visit` → belongs to `Patient`, `Doctor`, `Treatment`

**Soft delete pattern**: `Patient`, `Visit`, `FileUpload` all have `is_deleted = Column(Boolean, default=False)`. Never hard-delete records. Restore via Admin → Deleted Records.

`User` has `must_change_password` column — set to `True` on auto-created admin account to force password change on first login.

Auto-generated IDs: patients `P0001`, visits `V0001`, files `F00001`.

### Services (`app/services/`)
- **`backup_service.py`**: SQLite gzip copy with optional Fernet encryption (set `BACKUP_PASSPHRASE` env var). APScheduler runs daily at 2 AM. `create_pre_upgrade_backup()` called before migrations. Keeps last 30 backups.
- **`ai_service.py`**: **Stubbed out** — returns `is_ai_available() = False`. AI features removed for desktop stability.
- **`notification_service.py`**: Email (SMTP/Gmail) for appointment alerts. WhatsApp/Twilio removed.

### Templates
All templates use CDN-loaded **TailwindCSS**, **Alpine.js**, and **Chart.js** — no build step. `clinic/base.html` provides the sidebar layout.

## Key Implementation Details

- **WAL mode**: Enabled via `@event.listens_for(Engine, "connect")` in `app/__init__.py`. Sets `journal_mode=WAL`, `synchronous=NORMAL`, `foreign_keys=ON`, `mmap_size=256MB`.
- **Soft delete**: Query active records with `.filter_by(is_deleted=False)`. Restore via `admin.restore_*` routes.
- **Force password change**: After auto-init, `User.must_change_password=True`. `auth.login` redirects to `auth.change_password` if set.
- **Tax logic** (`routes/tax.py`): Hard-coded Indian FY 2024-25 slabs (5%–30% + 4% cess). Cash excluded by default; UPI/Card/Bank Transfer always taxable.
- **File uploads**: `uploads/patients/{patient_id}/` with UUID filenames. `FileUpload.file_category` ∈ {xray, prescription, lab_report, treatment_photo, other}. 32 MB limit.
- **Backups**: `backups/` as `.gz` or `.gz.enc`. `BACKUP_PASSPHRASE` env var enables encryption.
- **CSRF**: Flask-WTF protects all POST. Forms must include `{{ csrf_token() }}` token.
- **Error pages**: Friendly 404/500/db_error pages in `templates/errors/` — no Flask traceback shown to dentist.
- **Logging**: File handler at `logs/clinic.log` (RotatingFileHandler, 5MB, 5 backups).
