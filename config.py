import os
import sys
from pathlib import Path
from dotenv import load_dotenv

if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys.executable).resolve().parent
else:
    BASE_DIR = Path(__file__).resolve().parent

# Force loading .env from BASE_DIR
load_dotenv(dotenv_path=BASE_DIR / ".env")

DATABASE_URL = f"sqlite:///{BASE_DIR / 'clinic.db'}"

UPLOAD_DIR = str(BASE_DIR / "uploads")
BACKUP_DIR = str(BASE_DIR / "backups")
LOG_DIR = str(BASE_DIR / "logs")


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
        DATABASE_URL,
    )


class DesktopConfig(Config):
    """
    Local desktop application config.
    Database and all storage live beside the executable.
    """
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        DATABASE_URL,
    )
    # Override directories to use BASE_DIR
    UPLOAD_DIR = UPLOAD_DIR
    BACKUP_DIR = BACKUP_DIR
    LOG_DIR = LOG_DIR


config = {
    "development": DevelopmentConfig,
    "desktop": DesktopConfig,
    "default": DevelopmentConfig,
}
