# Maruthi Dental Clinic — Local Desktop Management System

A private, **offline-first** clinic management desktop application for **Maruthi Dental Clinic**, Bangalore.

> **For the dentist**: See [INSTALL_GUIDE.md](INSTALL_GUIDE.md) instead of this file.

---

## Overview

| Item | Detail |
|------|--------|
| **Type** | Local Windows desktop application |
| **Database** | SQLite with WAL mode (clinic.db) |
| **Stack** | Flask · SQLAlchemy · Jinja2 · TailwindCSS · Alpine.js |
| **Launcher** | `MaruthiDentalClinic.exe` (double-click to start) |
| **Port** | http://127.0.0.1:5000 |
| **Backups** | backups/ (gzip, optional encrypted) |
| **Uploads** | uploads/patients/{patient_id}/ |

---

## Developer Setup (from source)

```powershell
# 1. Create virtual environment
python -m venv venv
venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Copy env file
copy .env.example .env
# Edit .env as needed

# 4. Initialise database (first time)
python init_db.py

# 5. Run development server
python run.py
# App opens at http://127.0.0.1:5000
```

---

## Building the EXE

```powershell
# From the project root, with venv active:
build_exe.bat
```

Output is in `dist\MaruthiDentalClinic\`. Copy that entire folder to the clinic PC.

**Requirements for building:**
- Python 3.11+
- `venv` created and requirements installed
- `clinic.ico` present in project root

---

## Running as Desktop App (development)

```powershell
python main.py
```

This starts Flask in a background thread and opens the browser automatically — same behaviour as the EXE.

---

## First-Run Behaviour

On first launch, if `clinic.db` does not exist:
1. `init_db.py --auto` runs automatically
2. Admin user is created with password `admin123`
3. A **forced password change** is required on first login
4. The default doctor (Dr. Susan Alex Thomas) is seeded

---

## Architecture

### Entry Points
| File | Purpose |
|------|---------|
| `main.py` | Desktop launcher — starts Flask + opens browser + tray icon |
| `run.py` | Dev server (Werkzeug, debug mode) |
| `init_db.py` | One-time DB init (supports `--auto` flag) |
| `build_exe.bat` | PyInstaller build script |

### Blueprints
| Blueprint | URL Prefix |
|-----------|-----------|
| auth | `/auth` |
| dashboard | `/clinic` |
| patients | `/clinic/patients` |
| visits | `/clinic/visits` |
| income | `/clinic/income` |
| expenses | `/clinic/expenses` |
| treatments | `/clinic/treatments` |
| appointments | `/clinic/appointments` |
| doctors | `/clinic/doctors` |
| files | `/clinic/files` |
| backup | `/clinic/backup` |
| reports | `/clinic/reports` |
| tax | `/clinic/tax` |
| admin | `/clinic/admin` |

### Data Safety
- **Soft delete only** — patients, visits, files are never hard-deleted
- Restore via Admin → Deleted Records
- Backups run daily at 2 AM via APScheduler
- SQLite WAL mode enabled for reliability
- Pre-upgrade backup auto-created before migrations

---

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `SECRET_KEY` | hardcoded default | Flask session secret |
| `ADMIN_PASSWORD` | `admin123` | Password set on first auto-run |
| `CLINIC_NAME` | Maruthi Dental Clinic | Shown in header |
| `CLINIC_DOCTOR` | Dr. Susan Alex Thomas | Default doctor |
| `SMTP_HOST` | smtp.gmail.com | Email notifications |
| `SMTP_PORT` | 587 | — |
| `SMTP_USER` | — | Gmail address |
| `SMTP_PASSWORD` | — | Gmail App Password |
| `DENTIST_EMAIL` | — | Notification recipient |
| `BACKUP_PASSPHRASE` | (empty) | Encrypts backups if set |

---

## What Was Removed (vs. original)

| Removed | Reason |
|---------|--------|
| `psycopg2` / PostgreSQL | Local SQLite only |
| `gunicorn` | Not needed for desktop |
| `twilio` | WhatsApp removed (stability focus) |
| `google-genai` | AI removed (stability focus) |
| `docker-compose.yml` | Not needed |
| `Dockerfile` | Not needed |
| AI routes & templates | Removed for now |

---

## License

Private internal use only — Maruthi Dental Clinic.
