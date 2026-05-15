"""
Database backup service — SQLite only.
Keeps the last 30 backups automatically.
Optional gzip+Fernet encryption via BACKUP_PASSPHRASE env var.
"""
import gzip
import logging
import os
import shutil
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)


def _ensure_backup_dir(backup_dir: str) -> Path:
    path = Path(backup_dir)
    path.mkdir(parents=True, exist_ok=True)
    return path


def _get_encryption_key():
    """
    Derive a Fernet key from BACKUP_PASSPHRASE env var.
    Returns None if not set (backups will be unencrypted gzip).
    """
    passphrase = os.environ.get("BACKUP_PASSPHRASE", "").strip()
    if not passphrase:
        return None
    try:
        from cryptography.fernet import Fernet
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
        import base64

        # Use a fixed salt derived from clinic name (not secret, just consistent)
        salt = b"MaruthiDentalClinic2024"
        kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=100_000)
        key = base64.urlsafe_b64encode(kdf.derive(passphrase.encode()))
        return key
    except ImportError:
        logger.warning("cryptography package not installed — backups will not be encrypted.")
        return None


def create_backup(app) -> dict:
    """
    Create a compressed (and optionally encrypted) SQLite backup.
    Returns {"success": bool, "filename": str, "path": str, "error": str|None}
    """
    backup_dir = _ensure_backup_dir(app.config["BACKUP_DIR"])
    db_url = app.config["SQLALCHEMY_DATABASE_URI"]
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    if "sqlite" not in db_url:
        return {"success": False, "filename": "", "path": "", "error": "Only SQLite databases are supported."}

    db_path_str = db_url.replace("sqlite:///", "")
    if not os.path.isabs(db_path_str):
        db_path_str = os.path.join(app.root_path, "..", db_path_str)
    db_path = Path(db_path_str).resolve()

    if not db_path.exists():
        return {"success": False, "filename": "", "path": "", "error": "Database file not found."}

    enc_key = _get_encryption_key()
    suffix = ".db.gz.enc" if enc_key else ".db.gz"
    backup_name = f"clinic_backup_{timestamp}{suffix}"
    backup_path = backup_dir / backup_name

    try:
        # Read the database bytes
        with open(db_path, "rb") as f_in:
            db_bytes = f_in.read()

        # Gzip compress
        import io
        buf = io.BytesIO()
        with gzip.GzipFile(fileobj=buf, mode="wb") as gz:
            gz.write(db_bytes)
        compressed = buf.getvalue()

        # Optionally encrypt
        if enc_key:
            from cryptography.fernet import Fernet
            fernet = Fernet(enc_key)
            final_data = fernet.encrypt(compressed)
        else:
            final_data = compressed

        backup_path.write_bytes(final_data)

        size = backup_path.stat().st_size
        logger.info("Backup created: %s (%s)", backup_name, _human_size(size))
        _cleanup_old_backups(backup_dir, keep=30)
        return {"success": True, "filename": backup_name, "path": str(backup_path), "error": None}

    except Exception as e:
        logger.error("Backup failed: %s", e)
        return {"success": False, "filename": "", "path": "", "error": str(e)}


def create_pre_upgrade_backup(app) -> dict:
    """
    Create a backup tagged 'pre_upgrade' before running migrations.
    This is called automatically by the desktop launcher before DB changes.
    """
    backup_dir = _ensure_backup_dir(app.config["BACKUP_DIR"])
    db_url = app.config["SQLALCHEMY_DATABASE_URI"]
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    if "sqlite" not in db_url:
        return {"success": False, "filename": "", "path": "", "error": "SQLite only."}

    db_path_str = db_url.replace("sqlite:///", "")
    if not os.path.isabs(db_path_str):
        db_path_str = os.path.join(app.root_path, "..", db_path_str)
    db_path = Path(db_path_str).resolve()

    if not db_path.exists():
        return {"success": True, "filename": "", "path": "", "error": None}  # no DB yet — OK

    backup_name = f"clinic_pre_upgrade_{timestamp}.db.gz"
    backup_path = backup_dir / backup_name
    try:
        with open(db_path, "rb") as f_in, gzip.open(backup_path, "wb") as f_out:
            shutil.copyfileobj(f_in, f_out)
        logger.info("Pre-upgrade backup: %s", backup_name)
        return {"success": True, "filename": backup_name, "path": str(backup_path), "error": None}
    except Exception as e:
        logger.error("Pre-upgrade backup failed: %s", e)
        return {"success": False, "filename": "", "path": "", "error": str(e)}


def list_backups(app) -> list:
    """Return sorted list of backup file info dicts (newest first)."""
    backup_dir = _ensure_backup_dir(app.config["BACKUP_DIR"])
    files = []
    for f in sorted(backup_dir.glob("clinic_backup_*.gz*"), reverse=True):
        stat = f.stat()
        files.append({
            "filename": f.name,
            "path": str(f),
            "size": stat.st_size,
            "size_display": _human_size(stat.st_size),
            "created": datetime.fromtimestamp(stat.st_mtime),
            "encrypted": f.name.endswith(".enc"),
        })
    return files


def _cleanup_old_backups(backup_dir: Path, keep: int = 30):
    all_backups = sorted(backup_dir.glob("clinic_backup_*.gz*"), reverse=True)
    for old in all_backups[keep:]:
        old.unlink(missing_ok=True)
        logger.info("Removed old backup: %s", old.name)


def _human_size(size: int) -> str:
    if size < 1024:
        return f"{size} B"
    elif size < 1024 * 1024:
        return f"{size / 1024:.1f} KB"
    return f"{size / (1024 * 1024):.1f} MB"


def schedule_daily_backup(app):
    """Register a daily backup job using APScheduler."""
    try:
        from apscheduler.schedulers.background import BackgroundScheduler
        from apscheduler.triggers.cron import CronTrigger

        scheduler = BackgroundScheduler(daemon=True)

        def _do_backup():
            with app.app_context():
                result = create_backup(app)
                if result["success"]:
                    logger.info("Scheduled backup OK: %s", result["filename"])
                else:
                    logger.error("Scheduled backup FAILED: %s", result["error"])

        scheduler.add_job(_do_backup, CronTrigger(hour=2, minute=0))
        scheduler.start()
        logger.info("Daily backup scheduler started (runs at 02:00).")
        return scheduler
    except ImportError:
        logger.warning("APScheduler not installed — daily backups disabled.")
        return None
