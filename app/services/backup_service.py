"""
Backup service — backs up BOTH clinic.db AND the uploads/ folder.
Keeps the last 30 backups automatically.
Optional gzip+Fernet encryption via BACKUP_PASSPHRASE env var.

Backup format:
  - clinic.db  → gzip-compressed SQLite snapshot
  - uploads/   → tar-archived alongside DB snapshot
  Both are bundled into a single .tar.gz (optionally .tar.gz.enc).
"""
import gzip
import io
import logging
import os
import shutil
import tarfile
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


def _resolve_db_path(app) -> Path | None:
    """Resolve the SQLite database file path from app config."""
    db_url = app.config.get("SQLALCHEMY_DATABASE_URI", "")
    if "sqlite" not in db_url:
        return None
    db_path_str = db_url.replace("sqlite:///", "")
    if not os.path.isabs(db_path_str):
        db_path_str = os.path.join(app.root_path, "..", db_path_str)
    return Path(db_path_str).resolve()


def create_backup(app) -> dict:
    """
    Create a compressed (and optionally encrypted) backup of clinic.db + uploads/.
    Returns {"success": bool, "filename": str, "path": str, "error": str|None}
    """
    backup_dir = _ensure_backup_dir(app.config["BACKUP_DIR"])
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    db_path = _resolve_db_path(app)
    if db_path is None:
        return {"success": False, "filename": "", "path": "", "error": "Only SQLite databases are supported."}
    if not db_path.exists():
        return {"success": False, "filename": "", "path": "", "error": "Database file not found."}

    upload_dir = Path(app.config.get("UPLOAD_DIR", "uploads"))
    enc_key = _get_encryption_key()
    suffix = ".tar.gz.enc" if enc_key else ".tar.gz"
    backup_name = f"clinic_backup_{timestamp}{suffix}"
    backup_path = backup_dir / backup_name

    try:
        raw_buf = io.BytesIO()
        with tarfile.open(fileobj=raw_buf, mode="w:gz") as tar:
            # Add the database
            tar.add(str(db_path), arcname="clinic.db")
            # Add the uploads folder if it exists
            if upload_dir.exists():
                tar.add(str(upload_dir), arcname="uploads")

        raw_data = raw_buf.getvalue()

        # Optionally encrypt
        if enc_key:
            from cryptography.fernet import Fernet
            fernet = Fernet(enc_key)
            final_data = fernet.encrypt(raw_data)
        else:
            final_data = raw_data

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
    Create a full backup (DB + uploads) tagged 'pre_upgrade' before migrations.
    Stored under backups/pre_migration/ to keep them separate from daily backups.
    """
    pre_mig_dir = _ensure_backup_dir(Path(app.config["BACKUP_DIR"]) / "pre_migration")
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    db_path = _resolve_db_path(app)
    if db_path is None:
        return {"success": False, "filename": "", "path": "", "error": "SQLite only."}
    if not db_path.exists():
        return {"success": True, "filename": "", "path": "", "error": None}  # no DB yet — OK

    upload_dir = Path(app.config.get("UPLOAD_DIR", "uploads"))
    backup_name = f"clinic_pre_migration_{timestamp}.tar.gz"
    backup_path = pre_mig_dir / backup_name
    try:
        with tarfile.open(str(backup_path), "w:gz") as tar:
            tar.add(str(db_path), arcname="clinic.db")
            if upload_dir.exists():
                tar.add(str(upload_dir), arcname="uploads")
        logger.info("Pre-migration backup: %s", backup_name)
        return {"success": True, "filename": backup_name, "path": str(backup_path), "error": None}
    except Exception as e:
        logger.error("Pre-migration backup failed: %s", e)
        return {"success": False, "filename": "", "path": "", "error": str(e)}


def list_backups(app) -> list:
    """Return sorted list of backup file info dicts (newest first)."""
    backup_dir = _ensure_backup_dir(app.config["BACKUP_DIR"])
    files = []
    for pattern in ("clinic_backup_*.tar.gz*", "clinic_backup_*.gz*"):
        for f in sorted(backup_dir.glob(pattern), reverse=True):
            if f.is_dir():
                continue
            stat = f.stat()
            files.append({
                "filename": f.name,
                "path": str(f),
                "size": stat.st_size,
                "size_display": _human_size(stat.st_size),
                "created": datetime.fromtimestamp(stat.st_mtime),
                "encrypted": f.name.endswith(".enc"),
            })
    # Deduplicate and sort newest first
    seen = set()
    unique = []
    for item in sorted(files, key=lambda x: x["created"], reverse=True):
        if item["filename"] not in seen:
            seen.add(item["filename"])
            unique.append(item)
    return unique


def _cleanup_old_backups(backup_dir: Path, keep: int = 30):
    all_backups = sorted(
        [f for pat in ("clinic_backup_*.tar.gz*", "clinic_backup_*.gz*")
         for f in backup_dir.glob(pat) if f.is_file()],
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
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
