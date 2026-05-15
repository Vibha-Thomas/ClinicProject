"""
Admin routes — available to admin role only.
Includes: restore deleted records, manage users.
"""
from flask import Blueprint, render_template, redirect, url_for, flash, abort
from flask_login import login_required, current_user
from app import db
from app.models.patient import Patient
from app.models.visit import Visit
from app.models.file_upload import FileUpload

admin_bp = Blueprint("admin", __name__)


def _admin_required():
    if not current_user.is_authenticated or current_user.role != "admin":
        abort(403)


@admin_bp.route("/deleted")
@login_required
def deleted_records():
    _admin_required()
    deleted_patients = Patient.query.filter_by(is_deleted=True).order_by(Patient.name).all()
    deleted_visits = Visit.query.filter_by(is_deleted=True).order_by(Visit.date.desc()).all()
    deleted_files = FileUpload.query.filter_by(is_deleted=True).order_by(FileUpload.upload_date.desc()).all()
    return render_template(
        "clinic/admin/deleted_records.html",
        deleted_patients=deleted_patients,
        deleted_visits=deleted_visits,
        deleted_files=deleted_files,
    )


@admin_bp.route("/restore/patient/<int:patient_id>", methods=["POST"])
@login_required
def restore_patient(patient_id):
    _admin_required()
    patient = Patient.query.get_or_404(patient_id)
    patient.is_deleted = False
    patient.is_active = True
    db.session.commit()
    flash(f"Patient '{patient.name}' has been restored.", "success")
    return redirect(url_for("admin.deleted_records"))


@admin_bp.route("/restore/visit/<int:visit_id>", methods=["POST"])
@login_required
def restore_visit(visit_id):
    _admin_required()
    visit = Visit.query.get_or_404(visit_id)
    visit.is_deleted = False
    db.session.commit()
    flash(f"Visit {visit.visit_id} has been restored.", "success")
    return redirect(url_for("admin.deleted_records"))


@admin_bp.route("/restore/file/<int:file_id>", methods=["POST"])
@login_required
def restore_file(file_id):
    _admin_required()
    fu = FileUpload.query.get_or_404(file_id)
    fu.is_deleted = False
    db.session.commit()
    flash(f"File '{fu.original_filename}' has been restored.", "success")
    return redirect(url_for("admin.deleted_records"))
