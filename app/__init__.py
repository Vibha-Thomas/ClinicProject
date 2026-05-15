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

    app.logger.info("Logging initialised → %s", log_file)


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
        db.create_all()
        _seed_defaults(app)
        _start_scheduler(app)

    return app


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
    """Start APScheduler for daily backups at 2 AM (best-effort)."""
    try:
        from app.services.backup_service import schedule_daily_backup
        schedule_daily_backup(app)
    except Exception as exc:
        app.logger.warning("Scheduler not started: %s", exc)
