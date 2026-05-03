"""
Database backup service.
SQLite: file copy. PostgreSQL: pg_dump.
Keeps the last 30 backups automatically.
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


def create_backup(app) -> dict:
    """
    Create a database backup.
    Returns {"success": bool, "filename": str, "path": str, "error": str|None}
    """
    backup_dir = _ensure_backup_dir(app.config["BACKUP_DIR"])
    db_url = app.config["SQLALCHEMY_DATABASE_URI"]
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    # ── SQLite backup ──────────────────────────────────────────────
    if "sqlite" in db_url:
        db_path_str = db_url.replace("sqlite:///", "")
        if not os.path.isabs(db_path_str):
            db_path_str = os.path.join(app.root_path, "..", db_path_str)
        db_path = Path(db_path_str).resolve()

        if not db_path.exists():
            return {"success": False, "filename": "", "path": "", "error": "Database file not found."}

        backup_name = f"clinic_backup_{timestamp}.db.gz"
        backup_path = backup_dir / backup_name

        try:
            with open(db_path, "rb") as f_in, gzip.open(backup_path, "wb") as f_out:
                shutil.copyfileobj(f_in, f_out)
            size = backup_path.stat().st_size
            logger.info(f"Backup created: {backup_name} ({size} bytes)")
            _cleanup_old_backups(backup_dir, keep=30)
            return {"success": True, "filename": backup_name, "path": str(backup_path), "error": None}
        except Exception as e:
            logger.error(f"Backup failed: {e}")
            return {"success": False, "filename": "", "path": "", "error": str(e)}

    # ── PostgreSQL backup ──────────────────────────────────────────
    elif "postgresql" in db_url:
        backup_name = f"clinic_backup_{timestamp}.sql.gz"
        backup_path = backup_dir / backup_name
        try:
            import subprocess
            result = subprocess.run(
                ["pg_dump", "--dbname", db_url],
                capture_output=True,
            )
            if result.returncode != 0:
                return {"success": False, "filename": "", "path": "", "error": result.stderr.decode()}

            with gzip.open(backup_path, "wb") as f_out:
                f_out.write(result.stdout)

            _cleanup_old_backups(backup_dir, keep=30)
            return {"success": True, "filename": backup_name, "path": str(backup_path), "error": None}
        except Exception as e:
            return {"success": False, "filename": "", "path": "", "error": str(e)}

    return {"success": False, "filename": "", "path": "", "error": "Unsupported database type."}


def list_backups(app) -> list:
    """Return sorted list of backup file info dicts (newest first)."""
    backup_dir = _ensure_backup_dir(app.config["BACKUP_DIR"])
    files = []
    for f in sorted(backup_dir.glob("clinic_backup_*.gz"), reverse=True):
        stat = f.stat()
        files.append({
            "filename": f.name,
            "path": str(f),
            "size": stat.st_size,
            "size_display": _human_size(stat.st_size),
            "created": datetime.fromtimestamp(stat.st_mtime),
        })
    return files


def _cleanup_old_backups(backup_dir: Path, keep: int = 30):
    all_backups = sorted(backup_dir.glob("clinic_backup_*.gz"), reverse=True)
    for old in all_backups[keep:]:
        old.unlink(missing_ok=True)
        logger.info(f"Removed old backup: {old.name}")


def _human_size(size: int) -> str:
    if size < 1024:
        return f"{size} B"
    elif size < 1024 * 1024:
        return f"{size / 1024:.1f} KB"
    return f"{size / (1024 * 1024):.1f} MB"


def schedule_daily_backup(app):
    """Register a daily backup job using APScheduler."""
    try:
        from apscheduler.schedulers.background import BackgroundScheduler  # type: ignore
        from apscheduler.triggers.cron import CronTrigger

        scheduler = BackgroundScheduler()

        def _do_backup():
            with app.app_context():
                result = create_backup(app)
                if result["success"]:
                    logger.info(f"Scheduled backup OK: {result['filename']}")
                else:
                    logger.error(f"Scheduled backup FAILED: {result['error']}")

        scheduler.add_job(_do_backup, CronTrigger(hour=2, minute=0))
        scheduler.start()
        logger.info("Daily backup scheduler started (runs at 02:00).")
        return scheduler
    except ImportError:
        logger.warning("APScheduler not installed — daily backups disabled.")
        return None
