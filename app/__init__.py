import logging
import logging.handlers
import os
from pathlib import Path

from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect
from flask_migrate import Migrate
from config import config

db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()
migrate = Migrate()


def _configure_logging(app):
    """Set up file + console logging for the desktop application."""
    log_dir = Path(app.config.get("LOG_DIR", "logs"))
    log_dir.mkdir(parents=True, exist_ok=True)

    log_file = log_dir / "clinic.log"

    formatter = logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    file_handler = logging.handlers.RotatingFileHandler(
        str(log_file), maxBytes=5 * 1024 * 1024, backupCount=5, encoding="utf-8"
    )
    file_handler.setFormatter(formatter)
    file_handler.setLevel(logging.INFO)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    console_handler.setLevel(logging.WARNING)

    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    root_logger.addHandler(file_handler)
    if app.debug:
        root_logger.addHandler(console_handler)

    app.logger.info("Logging initialised -> %s", log_file)


def _enable_wal_mode(app):
    """Enable SQLite WAL mode for much better reliability and concurrency."""
    if "sqlite" not in app.config.get("SQLALCHEMY_DATABASE_URI", ""):
        return
    try:
        from sqlalchemy import text, event
        from sqlalchemy.engine import Engine

        @event.listens_for(Engine, "connect")
        def _set_sqlite_pragma(dbapi_connection, connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.execute("PRAGMA synchronous=NORMAL")
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.execute("PRAGMA temp_store=MEMORY")
            cursor.execute("PRAGMA mmap_size=268435456")  # 256 MB
            cursor.close()

        app.logger.info("SQLite WAL mode enabled.")
    except Exception as exc:
        app.logger.warning("Could not enable WAL mode: %s", exc)


def create_app(config_name="default"):

    app = Flask(__name__)
    app.config.from_object(config[config_name])

    # Logging must be first
    _configure_logging(app)

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)

    # Enable WAL mode for SQLite reliability
    _enable_wal_mode(app)

    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please log in to access the clinic system."
    login_manager.login_message_category = "warning"

    # Inject clinic config into all templates
    @app.context_processor
    def inject_clinic_info():
        return {
            "clinic_name": app.config["CLINIC_NAME"],
            "clinic_doctor": app.config["CLINIC_DOCTOR"],
            "clinic_phone": app.config["CLINIC_PHONE"],
            "clinic_email": app.config["CLINIC_EMAIL"],
            "clinic_address": app.config["CLINIC_ADDRESS"],
        }

    # Register blueprints
    from app.routes.auth import auth_bp
    from app.routes.dashboard import dashboard_bp
    from app.routes.patients import patients_bp
    from app.routes.visits import visits_bp
    from app.routes.income import income_bp
    from app.routes.expenses import expenses_bp
    from app.routes.reports import reports_bp
    from app.routes.tax import tax_bp
    from app.routes.treatments import treatments_bp
    from app.routes.appointments import appointments_bp
    from app.routes.doctors import doctors_bp
    from app.routes.files import files_bp
    from app.routes.backup import backup_bp
    from app.routes.admin import admin_bp
    from app.routes.patient_files import patient_files_bp
    from app.routes.visit_files import visit_files_bp

    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(dashboard_bp, url_prefix="/clinic")
    app.register_blueprint(patients_bp, url_prefix="/clinic/patients")
    app.register_blueprint(visits_bp, url_prefix="/clinic/visits")
    app.register_blueprint(income_bp, url_prefix="/clinic/income")
    app.register_blueprint(expenses_bp, url_prefix="/clinic/expenses")
    app.register_blueprint(reports_bp, url_prefix="/clinic/reports")
    app.register_blueprint(tax_bp, url_prefix="/clinic/tax")
    app.register_blueprint(treatments_bp, url_prefix="/clinic/treatments")
    app.register_blueprint(appointments_bp, url_prefix="/clinic/appointments")
    app.register_blueprint(doctors_bp, url_prefix="/clinic/doctors")
    app.register_blueprint(files_bp, url_prefix="/clinic/files")
    app.register_blueprint(backup_bp, url_prefix="/clinic/backup")
    app.register_blueprint(admin_bp, url_prefix="/clinic/admin")
    app.register_blueprint(patient_files_bp, url_prefix="/clinic/patient-files")
    app.register_blueprint(visit_files_bp, url_prefix="/clinic/visit-files")

    @app.route("/")
    def index():
        from flask import redirect, url_for
        return redirect(url_for("dashboard.index"))

    # Friendly error pages
    @app.errorhandler(404)
    def not_found(e):
        from flask import render_template
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(e):
        from flask import render_template
        app.logger.error("Internal server error: %s", e)
        return render_template("errors/500.html"), 500

    @app.errorhandler(413)
    def too_large(e):
        from flask import flash, redirect, request
        flash("File too large. Maximum allowed size is 32 MB.", "error")
        return redirect(request.referrer or "/")

    from sqlalchemy.exc import OperationalError, SQLAlchemyError

    @app.errorhandler(OperationalError)
    def handle_operational_error(e):
        from flask import render_template
        app.logger.error("Database Operational Error: %s", e)
        return render_template("errors/db_error.html"), 500

    @app.errorhandler(SQLAlchemyError)
    def handle_db_error(e):
        from flask import render_template
        app.logger.error("Database Error: %s", e)
        return render_template("errors/db_error.html"), 500

    with app.app_context():
        # Import new models so SQLAlchemy registers their tables
        from app.models import patient_file, visit_file, audit_log, appointment  # noqa: F401
        db.create_all()
        _run_schema_migrations(app)
        _seed_defaults(app)
        _start_scheduler(app)

    return app


def _run_schema_migrations(app):
    """Dynamically run database schema migrations to add Google Calendar fields if missing."""
    try:
        from sqlalchemy import text
        # Check columns for doctors table
        res = db.session.execute(text("PRAGMA table_info(doctors)")).fetchall()
        columns = [row[1] for row in res]
        
        doctor_cols = {
            "google_calendar_enabled": "INTEGER DEFAULT 0",
            "google_calendar_id": "VARCHAR(255) DEFAULT 'primary'",
            "google_refresh_token": "TEXT",
            "google_access_token": "TEXT",
            "google_token_expiry": "DATETIME"
        }
        for col, col_type in doctor_cols.items():
            if col not in columns:
                app.logger.info("Migrating schema: Adding column %s to doctors", col)
                db.session.execute(text(f"ALTER TABLE doctors ADD COLUMN {col} {col_type}"))
        
        # Check columns for appointments table
        res = db.session.execute(text("PRAGMA table_info(appointments)")).fetchall()
        columns = [row[1] for row in res]
        
        appointment_cols = {
            "google_event_id": "VARCHAR(255)",
            "google_sync_status": "VARCHAR(50) DEFAULT 'pending'",
            "google_sync_error": "TEXT",
            "google_sync_retry_count": "INTEGER DEFAULT 0"
        }
        for col, col_type in appointment_cols.items():
            if col not in columns:
                app.logger.info("Migrating schema: Adding column %s to appointments", col)
                db.session.execute(text(f"ALTER TABLE appointments ADD COLUMN {col} {col_type}"))
        
        db.session.commit()
        app.logger.info("Schema migrations checked and completed successfully.")
    except Exception as exc:
        app.logger.error("Failed to run schema migrations: %s", exc)
        try:
            db.session.rollback()
        except Exception:
            pass



def _seed_defaults(app):
    """Seed the default doctor and ensure backup/upload/log dirs exist."""
    from app.models.doctor import Doctor

    # Create storage directories
    Path(app.config["UPLOAD_DIR"]).mkdir(parents=True, exist_ok=True)
    Path(app.config["BACKUP_DIR"]).mkdir(parents=True, exist_ok=True)
    Path(app.config["LOG_DIR"]).mkdir(parents=True, exist_ok=True)

    # Seed default doctor once
    if not Doctor.query.filter_by(is_default=True).first():
        default_dr = Doctor(
            name=app.config.get("CLINIC_DOCTOR", "Dr. Susan Alex Thomas"),
            specialization="General Dentist",
            phone=app.config.get("CLINIC_PHONE", "+91 9738539933"),
            is_default=True,
            is_active=True,
        )
        db.session.add(default_dr)
        db.session.commit()
        app.logger.info("Default doctor seeded: %s", default_dr.name)


def _start_scheduler(app):
    """Start APScheduler for daily backups at 2 AM and soft-delete cleanup at 3 AM."""
    try:
        from apscheduler.schedulers.background import BackgroundScheduler
        from apscheduler.triggers.cron import CronTrigger
        from app.services.backup_service import create_backup

        scheduler = BackgroundScheduler(daemon=True)

        # Daily backup at 02:00
        def _do_backup():
            with app.app_context():
                result = create_backup(app)
                if result["success"]:
                    app.logger.info("Scheduled backup OK: %s", result["filename"])
                else:
                    app.logger.error("Scheduled backup FAILED: %s", result["error"])

        # Soft-delete cleanup at 03:00 — permanently remove files deleted > 90 days ago
        def _cleanup_deleted_files():
            with app.app_context():
                _purge_old_soft_deletes(app)

        # Google Calendar sync worker running every 60 seconds
        def _sync_google_calendar():
            from app.services.google_calendar_service import run_sync_worker
            try:
                run_sync_worker(app)
            except Exception as e:
                app.logger.error("Failed running Google Calendar sync worker: %s", e)

        scheduler.add_job(_do_backup, CronTrigger(hour=2, minute=0))
        scheduler.add_job(_cleanup_deleted_files, CronTrigger(hour=3, minute=0))
        scheduler.add_job(_sync_google_calendar, "interval", seconds=60)
        scheduler.start()
        app.logger.info("Scheduler started (backup@02:00, cleanup@03:00, google_sync@60s).")
    except Exception as exc:
        app.logger.warning("Scheduler not started: %s", exc)



def _purge_old_soft_deletes(app):
    """Permanently delete PatientFile/VisitFile records soft-deleted > 90 days ago."""
    from datetime import timedelta
    from datetime import datetime as dt
    cutoff = dt.utcnow() - timedelta(days=90)
    try:
        from app.models.patient_file import PatientFile
        from app.models.visit_file import VisitFile
        import os

        for model in (PatientFile, VisitFile):
            old_files = model.query.filter(
                model.is_deleted == True,
                model.deleted_at != None,
                model.deleted_at < cutoff,
            ).all()
            for rec in old_files:
                # Remove physical file
                try:
                    if os.path.exists(rec.file_path):
                        os.remove(rec.file_path)
                    if rec.thumbnail_path and os.path.exists(rec.thumbnail_path):
                        os.remove(rec.thumbnail_path)
                except Exception as e:
                    app.logger.warning("Could not remove file %s: %s", rec.file_path, e)
                db.session.delete(rec)
            db.session.commit()
            app.logger.info("Purged %d old soft-deleted %s records.", len(old_files), model.__tablename__)
    except Exception as exc:
        app.logger.error("Soft-delete purge failed: %s", exc)
