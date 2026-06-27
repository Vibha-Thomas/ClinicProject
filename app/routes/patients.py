from datetime import date
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required
from sqlalchemy import func
from app import db
from app.models.patient import Patient
from app.models.visit import Visit
from app.models.income import Income

patients_bp = Blueprint("patients", __name__)


@patients_bp.route("/")
@login_required
def index():
    search = request.args.get("q", "").strip()
    page = request.args.get("page", 1, type=int)

    query = Patient.query.filter_by(is_active=True, is_deleted=False)
    if search:
        query = query.filter(
            db.or_(
                Patient.name.ilike(f"%{search}%"),
                Patient.phone.ilike(f"%{search}%"),
                Patient.patient_id.ilike(f"%{search}%"),
            )
        )

    patients = query.order_by(Patient.created_at.desc()).paginate(page=page, per_page=20, error_out=False)
    return render_template("clinic/patients/index.html", patients=patients, search=search)


@patients_bp.route("/new", methods=["GET", "POST"])
@login_required
def new():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        phone = request.form.get("phone", "").strip()

        if not name or not phone:
            flash("Name and phone are required.", "error")
            return render_template("clinic/patients/form.html", patient=None)

        age_str = request.form.get("age", "").strip()
        age = int(age_str) if age_str.isdigit() else None

        patient = Patient(
            patient_id=Patient.generate_patient_id(),
            name=name,
            age=age,
            gender=request.form.get("gender", ""),
            phone=phone,
            email=request.form.get("email", "").strip(),
            address=request.form.get("address", "").strip(),
            medical_notes=request.form.get("medical_notes", "").strip(),
            allergies=request.form.get("allergies", "").strip(),
            first_visit_date=date.today(),
        )
        db.session.add(patient)
        db.session.commit()
        flash(f"Patient {patient.name} added successfully! ID: {patient.patient_id}", "success")
        return redirect(url_for("patients.view", patient_id=patient.id))

    return render_template("clinic/patients/form.html", patient=None)


@patients_bp.route("/<int:patient_id>")
@login_required
def view(patient_id):
    from app.models.patient_file import PatientFile, FILE_CATEGORIES
    patient = Patient.query.get_or_404(patient_id)
    visits = patient.visits.filter_by(is_deleted=False).order_by(Visit.date.desc()).all()
    total_paid = db.session.query(func.sum(Income.amount)).filter_by(patient_id=patient_id).scalar() or 0.0
    patient_files = PatientFile.query.filter_by(
        patient_id=patient_id, is_deleted=False
    ).order_by(PatientFile.uploaded_at.desc()).all()
    return render_template(
        "clinic/patients/view.html",
        patient=patient,
        visits=visits,
        total_paid=total_paid,
        patient_files=patient_files,
        file_categories=FILE_CATEGORIES,
    )


@patients_bp.route("/<int:patient_id>/edit", methods=["GET", "POST"])
@login_required
def edit(patient_id):
    patient = Patient.query.get_or_404(patient_id)

    if request.method == "POST":
        patient.name = request.form.get("name", "").strip()
        patient.phone = request.form.get("phone", "").strip()
        age_str = request.form.get("age", "").strip()
        patient.age = int(age_str) if age_str.isdigit() else None
        patient.gender = request.form.get("gender", "")
        patient.email = request.form.get("email", "").strip()
        patient.address = request.form.get("address", "").strip()
        patient.medical_notes = request.form.get("medical_notes", "").strip()
        patient.allergies = request.form.get("allergies", "").strip()
        db.session.commit()
        flash("Patient updated successfully.", "success")
        return redirect(url_for("patients.view", patient_id=patient.id))

    return render_template("clinic/patients/form.html", patient=patient)


@patients_bp.route("/<int:patient_id>/delete", methods=["POST"])
@login_required
def delete(patient_id):
    patient = Patient.query.get_or_404(patient_id)
    patient.is_deleted = True
    patient.is_active = False
    db.session.commit()
    flash(f"Patient {patient.name} has been archived. You can restore them from Admin → Deleted Records.", "info")
    return redirect(url_for("patients.index"))


@patients_bp.route("/search-api")
@login_required
def search_api():
    q = request.args.get("q", "").strip()
    if len(q) < 2:
        return jsonify([])
    patients = Patient.query.filter(
        db.or_(
            Patient.name.ilike(f"%{q}%"),
            Patient.phone.ilike(f"%{q}%"),
        ),
        Patient.is_active == True,
    ).limit(10).all()
    return jsonify([
        {"id": p.id, "name": p.name, "patient_id": p.patient_id, "phone": p.phone}
        for p in patients
    ])
