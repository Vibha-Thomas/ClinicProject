import os
import uuid
import mimetypes
from pathlib import Path
from werkzeug.utils import secure_filename
from flask import (
    Blueprint, request, redirect, url_for, flash,
    send_file, abort, current_app, jsonify, render_template
)
from flask_login import login_required
from app import db
from app.models.file_upload import FileUpload, FILE_CATEGORIES
from app.models.patient import Patient
from app.models.visit import Visit

files_bp = Blueprint("files", __name__)

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "pdf", "dcm", "bmp", "tiff", "webp"}


def _allowed(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def _patient_upload_dir(patient_id: int) -> Path:
    upload_root = Path(current_app.config["UPLOAD_DIR"])
    path = upload_root / "patients" / str(patient_id)
    path.mkdir(parents=True, exist_ok=True)
    return path


@files_bp.route("/upload/<int:visit_id>", methods=["POST"])
@login_required
def upload(visit_id):
    visit = Visit.query.get_or_404(visit_id)
    patient_id = visit.patient_id

    uploaded = request.files.getlist("files")
    file_type = request.form.get("file_type", "other")
    file_category = request.form.get("file_category", "other")

    if not uploaded or all(f.filename == "" for f in uploaded):
        flash("No files selected.", "error")
        return redirect(url_for("visits.view", visit_id=visit_id))

    saved_count = 0
    for f in uploaded:
        if f.filename == "":
            continue
        if not _allowed(f.filename):
            flash(f"File type not allowed: {f.filename}", "error")
            continue

        original_name = secure_filename(f.filename)
        ext = original_name.rsplit(".", 1)[-1].lower()
        unique_name = f"{uuid.uuid4().hex}.{ext}"
        dest_dir = _patient_upload_dir(patient_id)
        dest_path = dest_dir / unique_name
        f.save(str(dest_path))

        mime, _ = mimetypes.guess_type(original_name)
        size = dest_path.stat().st_size

        fu = FileUpload(
            file_id=FileUpload.generate_file_id(),
            visit_id=visit_id,
            patient_id=patient_id,
            original_filename=original_name,
            stored_filename=unique_name,
            file_path=str(dest_path),
            file_type=file_type,
            file_category=file_category,
            file_size=size,
            mime_type=mime or "application/octet-stream",
        )
        db.session.add(fu)
        saved_count += 1

    db.session.commit()
    if saved_count:
        flash(f"{saved_count} file(s) uploaded successfully.", "success")
    return redirect(url_for("visits.view", visit_id=visit_id))


@files_bp.route("/upload/patient/<int:patient_id>", methods=["POST"])
@login_required
def upload_for_patient(patient_id):
    """Upload files directly to a patient (not tied to a specific visit)."""
    patient = Patient.query.get_or_404(patient_id)

    uploaded = request.files.getlist("files")
    file_category = request.form.get("file_category", "other")

    if not uploaded or all(f.filename == "" for f in uploaded):
        flash("No files selected.", "error")
        return redirect(url_for("patients.view", patient_id=patient_id))

    saved_count = 0
    for f in uploaded:
        if f.filename == "":
            continue
        if not _allowed(f.filename):
            flash(f"File type not allowed: {f.filename}", "error")
            continue

        original_name = secure_filename(f.filename)
        ext = original_name.rsplit(".", 1)[-1].lower()
        unique_name = f"{uuid.uuid4().hex}.{ext}"
        dest_dir = _patient_upload_dir(patient_id)
        dest_path = dest_dir / unique_name
        f.save(str(dest_path))

        mime, _ = mimetypes.guess_type(original_name)
        size = dest_path.stat().st_size

        fu = FileUpload(
            file_id=FileUpload.generate_file_id(),
            visit_id=None,
            patient_id=patient_id,
            original_filename=original_name,
            stored_filename=unique_name,
            file_path=str(dest_path),
            file_type=file_category,
            file_category=file_category,
            file_size=size,
            mime_type=mime or "application/octet-stream",
        )
        db.session.add(fu)
        saved_count += 1

    db.session.commit()
    if saved_count:
        flash(f"{saved_count} file(s) uploaded successfully.", "success")
    return redirect(url_for("patients.view", patient_id=patient_id))


@files_bp.route("/gallery/patient/<int:patient_id>")
@login_required
def patient_gallery(patient_id):
    """All files for a patient across all visits."""
    patient = Patient.query.get_or_404(patient_id)
    category_filter = request.args.get("category", "")
    query = FileUpload.query.filter_by(patient_id=patient_id, is_deleted=False)
    if category_filter:
        query = query.filter_by(file_category=category_filter)
    files = query.order_by(FileUpload.upload_date.desc()).all()
    return render_template(
        "clinic/files/patient_gallery.html",
        patient=patient,
        files=files,
        categories=FILE_CATEGORIES,
        active_category=category_filter,
    )


@files_bp.route("/view/<int:file_id>")
@login_required
def view(file_id):
    fu = FileUpload.query.filter_by(id=file_id, is_deleted=False).first_or_404()
    path = Path(fu.file_path)
    if not path.exists():
        abort(404)
    return send_file(str(path), mimetype=fu.mime_type, download_name=fu.original_filename)


@files_bp.route("/download/<int:file_id>")
@login_required
def download(file_id):
    fu = FileUpload.query.filter_by(id=file_id, is_deleted=False).first_or_404()
    path = Path(fu.file_path)
    if not path.exists():
        abort(404)
    return send_file(str(path), as_attachment=True, download_name=fu.original_filename)


@files_bp.route("/delete/<int:file_id>", methods=["POST"])
@login_required
def delete(file_id):
    fu = FileUpload.query.get_or_404(file_id)
    visit_id = fu.visit_id
    patient_id = fu.patient_id

    # Soft delete — don't remove the physical file
    fu.is_deleted = True
    db.session.commit()
    flash("File removed. You can restore it from Admin → Deleted Records.", "info")

    if visit_id:
        return redirect(url_for("visits.view", visit_id=visit_id))
    return redirect(url_for("patients.view", patient_id=patient_id))
