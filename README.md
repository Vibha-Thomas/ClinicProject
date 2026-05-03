# Maruthi Dental Clinic — Management System

A private, production-ready clinic management dashboard for daily use at **Maruthi Dental Clinic**, Bangalore. Built with Flask + SQLAlchemy. Replaces paper records with a fast digital system for patient tracking, visit records, imaging, appointments, income/expenses, tax estimation, and AI-assisted history summaries.

---

## Quick Start

### 1. Clone & Set Up Environment

```bash
git clone <repo-url>
cd ClinicProject

# Create & activate virtual environment
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS / Linux:
source venv/bin/activate

pip install -r requirements.txt
```

### 2. Configure Environment

Copy the example env file and fill in your settings:

```bash
copy .env.example .env   # Windows
# or
cp .env.example .env     # macOS/Linux
```

Edit `.env` — see the [Environment Variables](#environment-variables) section below.

### 3. Initialise the Database

Run once on a fresh install:

```bash
python init_db.py
```

This will:
- Create all database tables (empty — no dummy data)
- Seed **Dr. Susan Alex Thomas** as the default doctor
- Create the **admin** user account (you'll be prompted for a password)

### 4. Run

```bash
python run.py
```

Open your browser at **http://127.0.0.1:5000** and log in with `admin`.

---

## Environment Variables

Copy `.env.example` to `.env` and configure:

| Variable | Required | Default | Description |
|---|---|---|---|
| `SECRET_KEY` | ✅ | *(change this!)* | Flask session secret — use a long random string |
| `DATABASE_URL` | — | SQLite `clinic.db` | PostgreSQL URL for production |
| `ADMIN_PASSWORD` | — | *(prompt)* | Admin password for `init_db.py` (Docker / CI) |
| `CLINIC_NAME` | — | Maruthi Dental Clinic | Displayed in header |
| `CLINIC_DOCTOR` | — | Dr. Susan Alex Thomas | Default doctor name |
| `CLINIC_PHONE` | — | +91 9738539933 | Displayed in header |
| `CLINIC_EMAIL` | — | — | Clinic email |
| `CLINIC_ADDRESS` | — | Bangalore address | Displayed in header |
| `UPLOAD_DIR` | — | `./uploads` | Where patient files are stored |
| `BACKUP_DIR` | — | `./backups` | Where database backups are stored |

### WhatsApp Appointment Notifications (Twilio)

| Variable | Description |
|---|---|
| `TWILIO_ACCOUNT_SID` | From your Twilio console |
| `TWILIO_AUTH_TOKEN` | From your Twilio console |
| `TWILIO_WHATSAPP_FROM` | Twilio sandbox number (e.g. `whatsapp:+14155238886`) |
| `DENTIST_WHATSAPP` | Dentist's WhatsApp number (e.g. `whatsapp:+919738539933`) |

To enable:
1. Create a free Twilio account at [twilio.com](https://www.twilio.com)
2. Join the WhatsApp sandbox
3. Fill in the four variables above
4. WhatsApp messages are sent automatically when an appointment is created

### Email Notifications (SMTP)

| Variable | Description |
|---|---|
| `SMTP_HOST` | e.g. `smtp.gmail.com` |
| `SMTP_PORT` | e.g. `587` |
| `SMTP_USER` | Your Gmail address |
| `SMTP_PASSWORD` | Gmail [App Password](https://support.google.com/accounts/answer/185833) |
| `DENTIST_EMAIL` | Email address to send notifications to |

### AI Patient History Assistant (OpenAI-compatible)

| Variable | Description |
|---|---|
| `AI_API_KEY` | Your API key (OpenAI, Groq, Mistral, Ollama, etc.) |
| `AI_BASE_URL` | API base URL (default: `https://api.openai.com/v1`) |
| `AI_MODEL` | Model name (default: `gpt-4o-mini`) |

The AI feature is optional — the app works fully without it. To use a local model (e.g. Ollama):

```
AI_BASE_URL=http://localhost:11434/v1
AI_API_KEY=ollama
AI_MODEL=llama3
```

---

## Features

| Feature | Description |
|---|---|
| **Patient Management** | Fast create/search, medical history, allergies, notes |
| **Visit Records** | Full dental clinical record: complaint, examination, diagnosis, treatment plan, treatment performed, medications, follow-up |
| **File Uploads** | X-rays, photos, scans per visit — preview & download |
| **Appointments** | Schedule manually, today's schedule on dashboard, WhatsApp alerts |
| **Income** | Auto-recorded from visits, Cash/UPI/Card/Bank Transfer |
| **Expenses** | Manual entry by category (Rent, Materials, Salary, etc.) |
| **Tax Estimation** | Separates cash vs online income; optional cash-to-tax inclusion |
| **Reports & Analytics** | Revenue trends, treatment frequency charts |
| **Doctors** | Default doctor + add specialists (Orthodontist, Endodontist, etc.) |
| **AI Assistant** | AI-generated patient history summaries (OpenAI-compatible) |
| **Backup** | Manual + daily automatic database backups |

---

## Project Structure

```
app/
├── models/         # SQLAlchemy models (Patient, Visit, Doctor, Appointment, …)
├── routes/         # Flask Blueprints (patients, visits, income, tax, ai, …)
├── services/       # AI, backup, notification services
├── templates/      # Jinja2 HTML templates (TailwindCSS + AlpineJS)
├── static/         # CSS, JS, images
└── utils/          # Shared helpers

config.py           # Environment-based configuration
init_db.py          # One-shot DB initialisation script
run.py              # Development server entry point
Dockerfile          # Docker build file
docker-compose.yml  # Docker Compose with PostgreSQL
```

---

## Production Deployment

### Option A — Docker

```bash
# Build & start
docker-compose up -d --build

# Init the database inside the container
docker-compose exec web python init_db.py

# Open http://localhost:5000
```

Set all environment variables in `.env` before running.

### Option B — Manual (Linux/VPS)

1. Install Python 3.11+, set up venv, install requirements
2. Set `DATABASE_URL` to a PostgreSQL connection string
3. Set `FLASK_ENV=production` and a strong `SECRET_KEY`
4. Run behind **Gunicorn** + **Nginx**:

```bash
gunicorn -w 4 -b 0.0.0.0:8000 "app:create_app('production')"
```

5. Configure Nginx to proxy `localhost:8000` with SSL

---

## Backup

- **Manual**: Go to **Backup** in the sidebar → "Create Backup Now"
- **Automatic**: A daily backup job runs on app startup (APScheduler)
- Backups are stored in `/backups/` as `.gz` archives
- Download via the Backup page and copy to external storage regularly

---

## Clinic Information

**Maruthi Dental Clinic**  
Dr. Susan Alex Thomas  
98, 10th Main, 1st Cross, Maruthi Nagar, Mallaeshpalya  
New Thippasandra PO, Bangalore 560075  
📞 +91 9738539933

---

## Security

- All pages require login (Flask-Login)
- Passwords hashed with Werkzeug PBKDF2
- CSRF protection on all forms (Flask-WTF)
- Session cookies with `HttpOnly` and `Secure` flags in production
- File uploads restricted to safe MIME types

---

## License

Private internal use only — Maruthi Dental Clinic.
