import os
import sys
from dotenv import load_dotenv

load_dotenv()


def _get_base_dir():
    """
    Resolve the application base directory correctly whether running:
    - as a PyInstaller --onedir exe  (sys.frozen is set, use sys.executable dir)
    - as a plain Python script       (use this file's directory)
    """
    if getattr(sys, "frozen", False):
        # Running inside PyInstaller bundle
        return os.path.dirname(sys.executable)
    return os.path.abspath(os.path.dirname(__file__))


BASE_DIR = _get_base_dir()

# Allow main.py to override base dir via environment variable
APP_BASE_DIR = os.environ.get("APP_BASE_DIR", BASE_DIR)

UPLOAD_DIR = os.path.join(APP_BASE_DIR, "uploads")
BACKUP_DIR = os.path.join(APP_BASE_DIR, "backups")
LOG_DIR = os.path.join(APP_BASE_DIR, "logs")


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "maruthi-dental-local-secret-key-2024")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    WTF_CSRF_ENABLED = True
    MAX_CONTENT_LENGTH = 32 * 1024 * 1024  # 32 MB

    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "pdf", "dcm", "bmp", "tiff", "webp"}

    # Clinic info (hard-coded defaults for Maruthi Dental Clinic)
    CLINIC_NAME = os.environ.get("CLINIC_NAME", "Maruthi Dental Clinic")
    CLINIC_DOCTOR = os.environ.get("CLINIC_DOCTOR", "Dr. Susan Alex Thomas")
    CLINIC_PHONE = os.environ.get("CLINIC_PHONE", "+91 9738539933")
    CLINIC_EMAIL = os.environ.get("CLINIC_EMAIL", "")
    CLINIC_ADDRESS = os.environ.get(
        "CLINIC_ADDRESS",
        "98, 10th Main, 1st Cross, Maruthi Nagar, Mallaeshpalya, New Thippasandra PO, Bangalore 560075",
    )

    # Email notifications (Gmail SMTP only)
    SMTP_HOST = os.environ.get("SMTP_HOST", "smtp.gmail.com")
    SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))
    SMTP_USER = os.environ.get("SMTP_USER", "")
    SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD", "")
    DENTIST_EMAIL = os.environ.get("DENTIST_EMAIL", "")

    # Directories
    UPLOAD_DIR = UPLOAD_DIR
    BACKUP_DIR = BACKUP_DIR
    LOG_DIR = LOG_DIR

    # Session security
    SESSION_COOKIE_HTTPONLY = True
    PERMANENT_SESSION_LIFETIME = 28800  # 8 hours in seconds


class DevelopmentConfig(Config):
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        f"sqlite:///{os.path.join(BASE_DIR, 'clinic.db')}",
    )


class DesktopConfig(Config):
    """
    Local desktop application config.
    Database and all storage live beside the executable.
    """
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        f"sqlite:///{os.path.join(APP_BASE_DIR, 'clinic.db')}",
    )
    # Override directories to use APP_BASE_DIR
    UPLOAD_DIR = os.path.join(APP_BASE_DIR, "uploads")
    BACKUP_DIR = os.path.join(APP_BASE_DIR, "backups")
    LOG_DIR = os.path.join(APP_BASE_DIR, "logs")


config = {
    "development": DevelopmentConfig,
    "desktop": DesktopConfig,
    "default": DevelopmentConfig,
}
