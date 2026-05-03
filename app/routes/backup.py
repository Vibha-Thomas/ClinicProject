from pathlib import Path
from flask import Blueprint, render_template, redirect, url_for, flash, send_file, current_app
from flask_login import login_required
from app.services.backup_service import create_backup, list_backups

backup_bp = Blueprint("backup", __name__)


@backup_bp.route("/")
@login_required
def index():
    backups = list_backups(current_app._get_current_object())
    return render_template("clinic/backup.html", backups=backups)


@backup_bp.route("/create", methods=["POST"])
@login_required
def create():
    result = create_backup(current_app._get_current_object())
    if result["success"]:
        flash(f"Backup created: {result['filename']}", "success")
    else:
        flash(f"Backup failed: {result['error']}", "error")
    return redirect(url_for("backup.index"))


@backup_bp.route("/download/<path:filename>")
@login_required
def download(filename):
    backup_dir = Path(current_app.config["BACKUP_DIR"])
    filepath = backup_dir / filename

    # Security: ensure path stays within backup dir
    try:
        filepath.resolve().relative_to(backup_dir.resolve())
    except ValueError:
        flash("Invalid file path.", "error")
        return redirect(url_for("backup.index"))

    if not filepath.exists():
        flash("Backup file not found.", "error")
        return redirect(url_for("backup.index"))

    return send_file(str(filepath), as_attachment=True, download_name=filename)
