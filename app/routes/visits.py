from datetime import datetime, date
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required
from app import db
from app.models.visit import Visit
from app.models.patient import Patient
from app.models.prescription import Prescription
from app.models.treatment import Treatment
from app.models.income import Income
from app.models.doctor import Doctor

visits_bp = Blueprint("visits", __name__)


def _save_prescriptions(visit_id, form):
    for i, med in enumerate(form.getlist("medicine_name[]")):
        if med.strip():
            dosages = form.getlist("dosage[]")
            frequencies = form.getlist("frequency[]")
            durations = form.getlist("duration[]")
            instructions_list = form.getlist("instructions[]")
            db.session.add(Prescription(
                visit_id=visit_id,
                medicine_name=med.strip(),
                dosage=dosages[i] if i < len(dosages) else "",
                frequency=frequencies[i] if i < len(frequencies) else "",
                duration=durations[i] if i < len(durations) else "",
                instructions=instructions_list[i] if i < len(instructions_list) else "",
            ))


def _record_income(visit, patient):
    if visit.cost > 0 and visit.payment_status == "Paid":
        treatment_name = (
            visit.treatment_type.name if visit.treatment_type
            else (visit.treatment_performed or "Consultation")[:60]
        )
        db.session.add(Income(
            date=visit.date,
            patient_id=patient.id,
            visit_id=visit.id,
            treatment_name=treatment_name,
            amount=visit.cost,
            payment_method=visit.payment_method,
            include_in_tax=Income.tax_default_for(visit.payment_method),
        ))


@visits_bp.route("/new", methods=["GET", "POST"])
@visits_bp.route("/new/<int:patient_id>", methods=["GET", "POST"])
@login_required
def new(patient_id=None):
    treatments = Treatment.query.filter_by(is_active=True).order_by(Treatment.name).all()
    patients = Patient.query.filter_by(is_active=True).order_by(Patient.name).all()
    doctors = Doctor.query.filter_by(is_active=True).order_by(
        Doctor.is_default.desc(), Doctor.name
    ).all()
    selected_patient = Patient.query.get(patient_id) if patient_id else None

    if request.method == "POST":
        pid = request.form.get("patient_id")
        patient = Patient.query.get(pid)
        if not patient:
            flash("Please select a valid patient.", "error")
            return render_template(
                "clinic/visits/form.html",
                treatments=treatments, patients=patients, doctors=doctors,
                selected_patient=selected_patient, today=str(date.today()),
            )

        date_str = request.form.get("date") or str(date.today())
        try:
            visit_date = datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError:
            visit_date = date.today()

        try:
            cost = float(request.form.get("cost", 0))
        except ValueError:
            cost = 0.0

        next_appt = None
        next_str = request.form.get("next_appointment_date", "").strip()
        if next_str:
            try:
                next_appt = datetime.strptime(next_str, "%Y-%m-%d").date()
            except ValueError:
                pass

        visit = Visit(
            visit_id=Visit.generate_visit_id(),
            patient_id=patient.id,
            treatment_id=request.form.get("treatment_id") or None,
            doctor_id=request.form.get("doctor_id") or None,
            date=visit_date,
            chief_complaint=request.form.get("chief_complaint", "").strip(),
            on_examination=request.form.get("on_examination", "").strip(),
            diagnosis=request.form.get("diagnosis", "").strip(),
            treatment_plan=request.form.get("treatment_plan", "").strip(),
            treatment_performed=request.form.get("treatment_performed", "").strip(),
            notes=request.form.get("notes", "").strip(),
            next_appointment_date=next_appt,
            cost=cost,
            payment_method=request.form.get("payment_method", "Cash"),
            payment_status=request.form.get("payment_status", "Paid"),
        )
        db.session.add(visit)
        db.session.flush()

        _save_prescriptions(visit.id, request.form)
        _record_income(visit, patient)
        db.session.commit()

        flash(f"Visit {visit.visit_id} saved.", "success")
        return redirect(url_for("patients.view", patient_id=patient.id))

    return render_template(
        "clinic/visits/form.html",
        treatments=treatments,
        patients=patients,
        doctors=doctors,
        selected_patient=selected_patient,
        today=str(date.today()),
    )


@visits_bp.route("/<int:visit_id>")
@login_required
def view(visit_id):
    from app.models.visit_file import VisitFile
    from app.models.patient_file import FILE_CATEGORIES
    visit = Visit.query.get_or_404(visit_id)
    prescriptions = visit.prescriptions.all()
    # New visit-level files
    visit_files = VisitFile.query.filter_by(
        visit_id=visit_id, is_deleted=False
    ).order_by(VisitFile.uploaded_at.desc()).all()
    # Legacy FileUpload records — keep showing for backward compatibility
    legacy_files = visit.files.filter_by(is_deleted=False).order_by("upload_date").all()
    return render_template(
        "clinic/visits/view.html",
        visit=visit,
        prescriptions=prescriptions,
        visit_files=visit_files,
        legacy_files=legacy_files,
        file_categories=FILE_CATEGORIES,
    )


@visits_bp.route("/<int:visit_id>/edit", methods=["GET", "POST"])
@login_required
def edit(visit_id):
    visit = Visit.query.get_or_404(visit_id)
    treatments = Treatment.query.filter_by(is_active=True).order_by(Treatment.name).all()
    doctors = Doctor.query.filter_by(is_active=True).order_by(Doctor.name).all()

    if request.method == "POST":
        date_str = request.form.get("date") or str(date.today())
        try:
            visit.date = datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError:
            visit.date = date.today()

        visit.treatment_id = request.form.get("treatment_id") or None
        visit.doctor_id = request.form.get("doctor_id") or None
        visit.chief_complaint = request.form.get("chief_complaint", "").strip()
        visit.on_examination = request.form.get("on_examination", "").strip()
        visit.diagnosis = request.form.get("diagnosis", "").strip()
        visit.treatment_plan = request.form.get("treatment_plan", "").strip()
        visit.treatment_performed = request.form.get("treatment_performed", "").strip()
        visit.notes = request.form.get("notes", "").strip()
        visit.payment_method = request.form.get("payment_method", "Cash")
        visit.payment_status = request.form.get("payment_status", "Paid")

        try:
            visit.cost = float(request.form.get("cost", 0))
        except ValueError:
            visit.cost = 0.0

        next_str = request.form.get("next_appointment_date", "").strip()
        visit.next_appointment_date = (
            datetime.strptime(next_str, "%Y-%m-%d").date() if next_str else None
        )

        for rx in visit.prescriptions.all():
            db.session.delete(rx)
        _save_prescriptions(visit.id, request.form)

        if visit.income_record:
            visit.income_record.amount = visit.cost
            visit.income_record.payment_method = visit.payment_method
            visit.income_record.include_in_tax = Income.tax_default_for(visit.payment_method)
        elif visit.cost > 0 and visit.payment_status == "Paid":
            _record_income(visit, visit.patient)

        db.session.commit()
        flash("Visit updated.", "success")
        return redirect(url_for("visits.view", visit_id=visit.id))

    return render_template(
        "clinic/visits/edit.html",
        visit=visit,
        treatments=treatments,
        doctors=doctors,
        prescriptions=visit.prescriptions.all(),
    )


@visits_bp.route("/<int:visit_id>/delete", methods=["POST"])
@login_required
def delete(visit_id):
    visit = Visit.query.get_or_404(visit_id)
    patient_id = visit.patient_id
    if visit.income_record:
        db.session.delete(visit.income_record)
    db.session.delete(visit)
    db.session.commit()
    flash("Visit deleted.", "info")
    return redirect(url_for("patients.view", patient_id=patient_id))
