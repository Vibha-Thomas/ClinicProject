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


def create_app(config_name="default"):
    app = Flask(__name__)
    app.config.from_object(config[config_name])

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    csrf.init_app(app)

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
    from app.routes.ai_assistant import ai_bp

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
    app.register_blueprint(ai_bp, url_prefix="/clinic/ai")

    @app.route("/")
    def index():
        from flask import redirect, url_for
        return redirect(url_for("dashboard.index"))

    # Global Error Handling
    from sqlalchemy.exc import OperationalError, SQLAlchemyError

    @app.errorhandler(OperationalError)
    def handle_operational_error(e):
        app.logger.error(f"Database Operational Error: {e}")
        return "A database connection or schema error occurred. Please contact the administrator or run 'flask db upgrade'.", 500

    @app.errorhandler(SQLAlchemyError)
    def handle_db_error(e):
        app.logger.error(f"Database Error: {e}")
        return "An internal database error occurred. Please try again later.", 500

    with app.app_context():
        db.create_all()
        _seed_defaults(app)

    return app


def _seed_defaults(app):
    """Seed the default doctor and ensure backup/upload dirs exist."""
    import os
    from pathlib import Path
    from app.models.doctor import Doctor

    # Create storage directories
    Path(app.config["UPLOAD_DIR"]).mkdir(parents=True, exist_ok=True)
    Path(app.config["BACKUP_DIR"]).mkdir(parents=True, exist_ok=True)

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
