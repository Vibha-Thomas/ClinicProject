"""
patient_files.py — Routes for PatientFile (patient-level document uploads).

URL prefix: /clinic/patient-files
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
from app.models.patient_file import PatientFile, FILE_CATEGORIES
from app.models.patient import Patient
from app.services.file_utils import (
    validate_file, strip_exif_and_save, generate_thumbnail,
    make_stored_filename, patient_doc_dir, thumb_subdir,
)
from app.services.audit_service import log_action

logger = logging.getLogger(__name__)
patient_files_bp = Blueprint("patient_files", __name__)


# ── Upload ────────────────────────────────────────────────────────────────────

@patient_files_bp.route("/upload/<int:patient_id>", methods=["POST"])
@login_required
def upload(patient_id):
    patient = Patient.query.get_or_404(patient_id)
    upload_root = Path(current_app.config["UPLOAD_DIR"])
    doc_dir = patient_doc_dir(upload_root, patient_id)
    t_dir = thumb_subdir(doc_dir)

    files = request.files.getlist("files")
    file_category = request.form.get("file_category", "other")
    title = request.form.get("title", "").strip()
    is_ajax = request.headers.get("X-Requested-With") == "XMLHttpRequest"

    if not files or all(f.filename == "" for f in files):
        if is_ajax:
            return jsonify({"success": False, "error": "No files selected."}), 400
        flash("No files selected.", "error")
        return redirect(url_for("patients.view", patient_id=patient_id))

    saved, errors = [], []
    for f in files:
        if not f.filename:
            continue
        valid, mime_type, err = validate_file(f)
        if not valid:
            errors.append(f"{f.filename}: {err}")
            continue

        stored_name = make_stored_filename(f.filename)
        dest_path = doc_dir / stored_name
        try:
            file_size = strip_exif_and_save(f, dest_path, mime_type)
            thumb_name = generate_thumbnail(dest_path, mime_type, t_dir)

            pf = PatientFile(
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
            db.session.add(pf)
            db.session.flush()
            log_action("patient_file.upload", "patient_file", pf.id, f.filename)
            saved.append({
                "id": pf.id,
                "name": f.filename,
                "size": pf.size_display,
                "category": pf.category_display,
                "is_image": pf.is_image,
                "is_pdf": pf.is_pdf,
                "serve_url": url_for("patient_files.serve", file_id=pf.id),
                "thumb_url": url_for("patient_files.thumbnail", file_id=pf.id),
                "download_url": url_for("patient_files.download", file_id=pf.id),
                "delete_url": url_for("patient_files.delete", file_id=pf.id),
                "category_color": pf.category_color,
                "category_icon": pf.category_icon,
                "uploaded_at": pf.uploaded_at.strftime("%d %b %Y"),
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
    return redirect(url_for("patients.view", patient_id=patient_id) + "#tab-documents")


# ── Serve / Download / Thumbnail ─────────────────────────────────────────────

@patient_files_bp.route("/serve/<int:file_id>")
@login_required
def serve(file_id):
    pf = PatientFile.query.filter_by(id=file_id, is_deleted=False).first_or_404()
    path = Path(pf.file_path)
    if not path.exists():
        abort(404)
    return send_file(str(path), mimetype=pf.mime_type, download_name=pf.original_filename)


@patient_files_bp.route("/thumbnail/<int:file_id>")
@login_required
def thumbnail(file_id):
    pf = PatientFile.query.filter_by(id=file_id, is_deleted=False).first_or_404()
    if pf.thumbnail_path:
        tp = Path(pf.thumbnail_path)
        if tp.exists():
            return send_file(str(tp), mimetype="image/jpeg")
    # Fall back to serving the original
    path = Path(pf.file_path)
    if not path.exists():
        abort(404)
    return send_file(str(path), mimetype=pf.mime_type)


@patient_files_bp.route("/download/<int:file_id>")
@login_required
def download(file_id):
    pf = PatientFile.query.filter_by(id=file_id, is_deleted=False).first_or_404()
    path = Path(pf.file_path)
    if not path.exists():
        abort(404)
    return send_file(str(path), as_attachment=True, download_name=pf.original_filename)


# ── Delete / Restore ─────────────────────────────────────────────────────────

@patient_files_bp.route("/delete/<int:file_id>", methods=["POST"])
@login_required
def delete(file_id):
    pf = PatientFile.query.get_or_404(file_id)
    pf.is_deleted = True
    pf.deleted_at = datetime.utcnow()
    db.session.commit()
    log_action("patient_file.delete", "patient_file", pf.id, pf.original_filename)

    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return jsonify({"success": True})
    flash("File removed. You can restore it from the Deleted Files section.", "info")
    return redirect(url_for("patients.view", patient_id=pf.patient_id) + "#tab-documents")


@patient_files_bp.route("/restore/<int:file_id>", methods=["POST"])
@login_required
def restore(file_id):
    pf = PatientFile.query.get_or_404(file_id)
    pf.is_deleted = False
    pf.deleted_at = None
    db.session.commit()
    log_action("patient_file.restore", "patient_file", pf.id, pf.original_filename)

    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return jsonify({"success": True})
    flash("File restored.", "success")
    return redirect(url_for("patients.view", patient_id=pf.patient_id) + "#tab-documents")
