"""
visit_files.py — Routes for VisitFile (visit-level document uploads).

URL prefix: /clinic/visit-files
"""
import logging
from datetime import datetime
from pathlib import Path

from flask import (
    Blueprint, request, redirect, url_for, flash,
    send_file, abort, current_app, jsonify,
)
from flask_login import login_required, current_user

from app import db
from app.models.visit_file import VisitFile
from app.models.visit import Visit
from app.services.file_utils import (
    validate_file, strip_exif_and_save, generate_thumbnail,
    make_stored_filename, visit_file_dir, thumb_subdir,
)
from app.services.audit_service import log_action

logger = logging.getLogger(__name__)
visit_files_bp = Blueprint("visit_files", __name__)


# ── Upload ────────────────────────────────────────────────────────────────────

@visit_files_bp.route("/upload/<int:visit_id>", methods=["POST"])
@login_required
def upload(visit_id):
    visit = Visit.query.get_or_404(visit_id)
    patient_id = visit.patient_id
    upload_root = Path(current_app.config["UPLOAD_DIR"])
    v_dir = visit_file_dir(upload_root, patient_id, visit_id)
    t_dir = thumb_subdir(v_dir)

    files = request.files.getlist("files")
    file_category = request.form.get("file_category", "other")
    title = request.form.get("title", "").strip()
    is_ajax = request.headers.get("X-Requested-With") == "XMLHttpRequest"

    if not files or all(f.filename == "" for f in files):
        if is_ajax:
            return jsonify({"success": False, "error": "No files selected."}), 400
        flash("No files selected.", "error")
        return redirect(url_for("visits.view", visit_id=visit_id))

    saved, errors = [], []
    for f in files:
        if not f.filename:
            continue
        valid, mime_type, err = validate_file(f)
        if not valid:
            errors.append(f"{f.filename}: {err}")
            continue

        stored_name = make_stored_filename(f.filename)
        dest_path = v_dir / stored_name
        try:
            file_size = strip_exif_and_save(f, dest_path, mime_type)
            thumb_name = generate_thumbnail(dest_path, mime_type, t_dir)

            vf = VisitFile(
                visit_id=visit_id,
                patient_id=patient_id,
                title=title or f.filename,
                file_category=file_category,
                original_filename=f.filename,
                stored_filename=stored_name,
                file_path=str(dest_path),
                thumbnail_path=str(t_dir / thumb_name) if thumb_name else None,
                file_size=file_size,
                mime_type=mime_type,
                uploaded_by=current_user.username,
            )
            db.session.add(vf)
            db.session.flush()
            log_action("visit_file.upload", "visit_file", vf.id, f.filename)
            saved.append({
                "id": vf.id,
                "name": f.filename,
                "size": vf.size_display,
                "category": vf.category_display,
                "is_image": vf.is_image,
                "is_pdf": vf.is_pdf,
                "serve_url": url_for("visit_files.serve", file_id=vf.id),
                "thumb_url": url_for("visit_files.thumbnail", file_id=vf.id),
                "download_url": url_for("visit_files.download", file_id=vf.id),
                "delete_url": url_for("visit_files.delete", file_id=vf.id),
                "category_color": vf.category_color,
                "category_icon": vf.category_icon,
                "uploaded_at": vf.uploaded_at.strftime("%d %b %Y"),
            })
        except Exception as exc:
            logger.error("Upload failed for %s: %s", f.filename, exc)
            errors.append(f"{f.filename}: Upload failed.")

    db.session.commit()

    if is_ajax:
        return jsonify({"success": True, "saved": saved, "errors": errors})

    if saved:
        flash(f"{len(saved)} file(s) uploaded successfully.", "success")
    for e in errors:
        flash(e, "error")
    return redirect(url_for("visits.view", visit_id=visit_id) + "#visit-files")


# ── Serve / Download / Thumbnail ─────────────────────────────────────────────

@visit_files_bp.route("/serve/<int:file_id>")
@login_required
def serve(file_id):
    vf = VisitFile.query.filter_by(id=file_id, is_deleted=False).first_or_404()
    path = Path(vf.file_path)
    if not path.exists():
        abort(404)
    return send_file(str(path), mimetype=vf.mime_type, download_name=vf.original_filename)


@visit_files_bp.route("/thumbnail/<int:file_id>")
@login_required
def thumbnail(file_id):
    vf = VisitFile.query.filter_by(id=file_id, is_deleted=False).first_or_404()
    if vf.thumbnail_path:
        tp = Path(vf.thumbnail_path)
        if tp.exists():
            return send_file(str(tp), mimetype="image/jpeg")
    path = Path(vf.file_path)
    if not path.exists():
        abort(404)
    return send_file(str(path), mimetype=vf.mime_type)


@visit_files_bp.route("/download/<int:file_id>")
@login_required
def download(file_id):
    vf = VisitFile.query.filter_by(id=file_id, is_deleted=False).first_or_404()
    path = Path(vf.file_path)
    if not path.exists():
        abort(404)
    return send_file(str(path), as_attachment=True, download_name=vf.original_filename)


# ── Delete / Restore ─────────────────────────────────────────────────────────

@visit_files_bp.route("/delete/<int:file_id>", methods=["POST"])
@login_required
def delete(file_id):
    vf = VisitFile.query.get_or_404(file_id)
    vf.is_deleted = True
    vf.deleted_at = datetime.utcnow()
    db.session.commit()
    log_action("visit_file.delete", "visit_file", vf.id, vf.original_filename)

    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return jsonify({"success": True})
    flash("File removed.", "info")
    return redirect(url_for("visits.view", visit_id=vf.visit_id) + "#visit-files")


@visit_files_bp.route("/restore/<int:file_id>", methods=["POST"])
@login_required
def restore(file_id):
    vf = VisitFile.query.get_or_404(file_id)
    vf.is_deleted = False
    vf.deleted_at = None
    db.session.commit()
    log_action("visit_file.restore", "visit_file", vf.id, vf.original_filename)

    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return jsonify({"success": True})
    flash("File restored.", "success")
    return redirect(url_for("visits.view", visit_id=vf.visit_id) + "#visit-files")
