import os
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
BACKUP_DIR = os.path.join(BASE_DIR, "backups")


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "change-this-in-production")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    WTF_CSRF_ENABLED = True
    MAX_CONTENT_LENGTH = 32 * 1024 * 1024  # 32 MB

    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "pdf", "dcm", "bmp", "tiff", "webp"}

    # Clinic info
    CLINIC_NAME = os.environ.get("CLINIC_NAME", "Maruthi Dental Clinic")
    CLINIC_DOCTOR = os.environ.get("CLINIC_DOCTOR", "Dr. Susan Alex Thomas")
    CLINIC_PHONE = os.environ.get("CLINIC_PHONE", "+91 9738539933")
    CLINIC_EMAIL = os.environ.get("CLINIC_EMAIL", "")
    CLINIC_ADDRESS = os.environ.get(
        "CLINIC_ADDRESS",
        "98, 10th Main, 1st Cross, Maruthi Nagar, Mallaeshpalya, New Thippasandra PO, Bangalore 560075",
    )

    # Twilio WhatsApp
    TWILIO_ACCOUNT_SID = os.environ.get("TWILIO_ACCOUNT_SID", "")
    TWILIO_AUTH_TOKEN = os.environ.get("TWILIO_AUTH_TOKEN", "")
    TWILIO_WHATSAPP_FROM = os.environ.get("TWILIO_WHATSAPP_FROM", "whatsapp:+14155238886")
    DENTIST_WHATSAPP = os.environ.get("DENTIST_WHATSAPP", "")

    # SMTP Email
    SMTP_HOST = os.environ.get("SMTP_HOST", "smtp.gmail.com")
    SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))
    SMTP_USER = os.environ.get("SMTP_USER", "")
    SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD", "")
    DENTIST_EMAIL = os.environ.get("DENTIST_EMAIL", "")

    # AI Assistant (Gemini)
    GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
    GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")

    # Directories
    BACKUP_DIR = BACKUP_DIR
    UPLOAD_DIR = UPLOAD_DIR


class DevelopmentConfig(Config):
    DEBUG = True
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        f"sqlite:///{os.path.join(BASE_DIR, 'clinic.db')}",
    )


class ProductionConfig(Config):
    DEBUG = False
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", "").replace(
        "postgres://", "postgresql://"
    )


config = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "default": DevelopmentConfig,
}
