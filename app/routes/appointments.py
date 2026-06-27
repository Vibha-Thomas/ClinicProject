from datetime import date, datetime
import threading
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import login_required
from app import db
from app.models.appointment import Appointment, APPOINTMENT_STATUSES, TIME_SLOTS, PendingGoogleDeletion
from app.models.patient import Patient
from app.models.doctor import Doctor
from app.services.google_calendar_service import run_sync_worker

appointments_bp = Blueprint("appointments", __name__)


def trigger_async_sync():
    app = current_app._get_current_object()
    threading.Thread(target=run_sync_worker, args=(app,), daemon=True).start()


@appointments_bp.route("/")
@appointments_bp.route("/<string:status_filter>")
@login_required
def index(status_filter="Scheduled"):
    today = date.today()
    query = Appointment.query

    if status_filter and status_filter != "All":
        query = query.filter_by(status=status_filter)

    appointments = query.order_by(Appointment.date.asc(), Appointment.time.asc()).all()

    todays = (
        Appointment.query.filter_by(date=today, status="Scheduled")
        .order_by(Appointment.time.asc())
        .all()
    )

    upcoming = (
        Appointment.query.filter(
            Appointment.date > today, Appointment.status == "Scheduled"
        )
        .order_by(Appointment.date.asc(), Appointment.time.asc())
        .limit(10)
        .all()
    )

    return render_template(
        "clinic/appointments/index.html",
        appointments=appointments,
        todays=todays,
        upcoming=upcoming,
        statuses=APPOINTMENT_STATUSES,
        current_filter=status_filter,
        today=today,
    )


@appointments_bp.route("/new", methods=["GET", "POST"])
@appointments_bp.route("/new/<int:patient_id>", methods=["GET", "POST"])
@login_required
def new(patient_id=None):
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
                "clinic/appointments/form.html",
                patients=patients, doctors=doctors,
                selected_patient=selected_patient,
                time_slots=TIME_SLOTS, today=str(date.today()),
            )

        date_str = request.form.get("date", "")
        try:
            appt_date = datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError:
            flash("Invalid date.", "error")
            return render_template(
                "clinic/appointments/form.html",
                patients=patients, doctors=doctors,
                selected_patient=selected_patient,
                time_slots=TIME_SLOTS, today=str(date.today()),
            )

        appt = Appointment(
            patient_id=patient.id,
            doctor_id=request.form.get("doctor_id") or None,
            date=appt_date,
            time=request.form.get("time", "").strip(),
            reason=request.form.get("reason", "").strip(),
            notes=request.form.get("notes", "").strip(),
            status="Scheduled",
            google_sync_status="pending",
        )
        db.session.add(appt)
        db.session.commit()

        # Notifications (best-effort)
        try:
            from app.services.notification_service import (
                notify_appointment_created,
                email_appointment_created,
            )
            notify_appointment_created(appt)
            email_appointment_created(appt)
            appt.notification_sent = True
            db.session.commit()
        except Exception:
            pass

        trigger_async_sync()

        flash(
            f"Appointment scheduled: {patient.name} on {appt.display_datetime}.",
            "success",
        )
        return redirect(url_for("appointments.index"))


    return render_template(
        "clinic/appointments/form.html",
        patients=patients,
        doctors=doctors,
        selected_patient=selected_patient,
        time_slots=TIME_SLOTS,
        today=str(date.today()),
    )


@appointments_bp.route("/<int:appt_id>/edit", methods=["GET", "POST"])
@login_required
def edit(appt_id):
    appt = Appointment.query.get_or_404(appt_id)
    doctors = Doctor.query.filter_by(is_active=True).order_by(Doctor.name).all()

    if request.method == "POST":
        date_str = request.form.get("date", "")
        try:
            appt.date = datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError:
            flash("Invalid date.", "error")

        appt.time = request.form.get("time", "").strip()
        appt.reason = request.form.get("reason", "").strip()
        appt.notes = request.form.get("notes", "").strip()
        appt.doctor_id = request.form.get("doctor_id") or None
        new_status = request.form.get("status")
        if new_status in APPOINTMENT_STATUSES:
            appt.status = new_status

        appt.google_sync_status = "pending"
        appt.google_sync_error = None
        appt.google_sync_retry_count = 0

        db.session.commit()
        trigger_async_sync()
        flash("Appointment updated.", "success")
        return redirect(url_for("appointments.index"))

    return render_template(
        "clinic/appointments/edit.html",
        appt=appt,
        doctors=doctors,
        time_slots=TIME_SLOTS,
        statuses=APPOINTMENT_STATUSES,
    )


@appointments_bp.route("/<int:appt_id>/status", methods=["POST"])
@login_required
def update_status(appt_id):
    appt = Appointment.query.get_or_404(appt_id)
    new_status = request.form.get("status")
    if new_status in APPOINTMENT_STATUSES:
        appt.status = new_status
        appt.google_sync_status = "pending"
        appt.google_sync_error = None
        appt.google_sync_retry_count = 0
        db.session.commit()
        trigger_async_sync()
        flash(f"Marked as {new_status}.", "success")
    return redirect(url_for("appointments.index"))


@appointments_bp.route("/<int:appt_id>/delete", methods=["POST"])
@login_required
def delete(appt_id):
    appt = Appointment.query.get_or_404(appt_id)
    if appt.google_event_id and appt.doctor_id:
        doctor = Doctor.query.get(appt.doctor_id)
        if doctor and doctor.google_calendar_enabled:
            deletion = PendingGoogleDeletion(
                google_event_id=appt.google_event_id,
                doctor_id=appt.doctor_id,
                google_calendar_id=doctor.google_calendar_id or "primary"
            )
            db.session.add(deletion)
    db.session.delete(appt)
    db.session.commit()
    trigger_async_sync()
    flash("Appointment deleted.", "info")
    return redirect(url_for("appointments.index"))
