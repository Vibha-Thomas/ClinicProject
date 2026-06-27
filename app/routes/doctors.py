from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, session
import os
from flask_login import login_required
from app import db
from app.models.doctor import Doctor
from google_auth_oauthlib.flow import Flow
from app.services.crypto_service import encrypt_token
from app.services.google_calendar_service import get_oauth_config

doctors_bp = Blueprint("doctors", __name__)



@doctors_bp.route("/")
@login_required
def index():
    doctors = Doctor.query.filter_by(is_active=True).order_by(Doctor.is_default.desc(), Doctor.name).all()
    return render_template("clinic/doctors/index.html", doctors=doctors)


@doctors_bp.route("/new", methods=["GET", "POST"])
@login_required
def new():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        if not name:
            flash("Doctor name is required.", "error")
            return render_template("clinic/doctors/form.html", doctor=None)

        doctor = Doctor(
            name=name,
            specialization=request.form.get("specialization", "General Dentist").strip(),
            phone=request.form.get("phone", "").strip(),
        )
        db.session.add(doctor)
        db.session.commit()
        flash(f"Dr. {doctor.name} added successfully.", "success")
        return redirect(url_for("doctors.index"))

    return render_template("clinic/doctors/form.html", doctor=None)


@doctors_bp.route("/<int:doctor_id>/edit", methods=["GET", "POST"])
@login_required
def edit(doctor_id):
    doctor = Doctor.query.get_or_404(doctor_id)

    if request.method == "POST":
        doctor.name = request.form.get("name", "").strip()
        doctor.specialization = request.form.get("specialization", "").strip()
        doctor.phone = request.form.get("phone", "").strip()
        db.session.commit()
        flash("Doctor updated.", "success")
        return redirect(url_for("doctors.index"))

    return render_template("clinic/doctors/form.html", doctor=doctor)


@doctors_bp.route("/<int:doctor_id>/delete", methods=["POST"])
@login_required
def delete(doctor_id):
    doctor = Doctor.query.get_or_404(doctor_id)
    if doctor.is_default:
        flash("Cannot remove the default doctor.", "error")
    else:
        doctor.is_active = False
        db.session.commit()
        flash(f"{doctor.name} removed.", "info")
    return redirect(url_for("doctors.index"))


@doctors_bp.route("/api")
@login_required
def api_list():
    doctors = Doctor.query.filter_by(is_active=True).order_by(Doctor.name).all()
    return jsonify([
        {"id": d.id, "name": d.name, "specialization": d.specialization}
        for d in doctors
    ])


@doctors_bp.route("/<int:doctor_id>/connect-calendar")
@login_required
def connect_calendar(doctor_id):
    doctor = Doctor.query.get_or_404(doctor_id)
    client_config = get_oauth_config()
    if not client_config:
        flash("Google Calendar Client ID and Client Secret are not configured in your .env file.", "error")
        return redirect(url_for("doctors.edit", doctor_id=doctor.id))

    # Allow HTTP for OAuth callback in development/desktop
    os.environ["OAUTHLIB_INSECURE_TRANSPORT"] = "1"

    scopes = ["https://www.googleapis.com/auth/calendar.events"]
    try:
        flow = Flow.from_client_config(client_config, scopes=scopes)
        # Dynamic callback URL based on what user accesses in browser
        flow.redirect_uri = url_for("doctors.oauth2callback", _external=True)
        
        authorization_url, state = flow.authorization_url(
            access_type="offline",
            prompt="consent",
            include_granted_scopes="true"
        )
        
        session["oauth_state"] = state
        session["oauth_doctor_id"] = doctor.id
        return redirect(authorization_url)
    except Exception as e:
        from flask import current_app
        current_app.logger.error("OAuth init failed: %s", e)
        flash(f"Failed to initialize OAuth flow: {str(e)}", "error")
        return redirect(url_for("doctors.edit", doctor_id=doctor.id))


@doctors_bp.route("/oauth2callback")
@login_required
def oauth2callback():
    # Allow HTTP for OAuth callback in development/desktop
    os.environ["OAUTHLIB_INSECURE_TRANSPORT"] = "1"

    doctor_id = session.get("oauth_doctor_id")
    if not doctor_id:
        flash("Authentication session expired. Please try connecting again.", "error")
        return redirect(url_for("doctors.index"))

    doctor = Doctor.query.get_or_404(doctor_id)
    client_config = get_oauth_config()
    if not client_config:
        flash("OAuth configuration missing.", "error")
        return redirect(url_for("doctors.edit", doctor_id=doctor.id))

    scopes = ["https://www.googleapis.com/auth/calendar.events"]
    try:
        flow = Flow.from_client_config(client_config, scopes=scopes)
        flow.redirect_uri = url_for("doctors.oauth2callback", _external=True)

        # Retrieve request url safely, converting http to https if behind a proxy
        # but locally http is expected.
        req_url = request.url
        # If we got a loopback redirect (like 127.0.0.1 vs localhost), match what Google received
        flow.fetch_token(authorization_response=req_url)
        credentials = flow.credentials

        # Encrypt and save token details
        doctor.google_refresh_token = encrypt_token(credentials.refresh_token)
        doctor.google_access_token = encrypt_token(credentials.token)
        doctor.google_token_expiry = credentials.expiry
        doctor.google_calendar_enabled = True
        doctor.google_calendar_id = "primary"  # Default calendar

        db.session.commit()
        flash("Google Calendar connected successfully!", "success")
    except Exception as e:
        from flask import current_app
        current_app.logger.error("OAuth callback failed: %s", e)
        flash(f"Failed to connect Google Calendar: {str(e)}", "error")
    finally:
        # Cleanup session
        session.pop("oauth_state", None)
        session.pop("oauth_doctor_id", None)

    return redirect(url_for("doctors.edit", doctor_id=doctor.id))


@doctors_bp.route("/<int:doctor_id>/disconnect-calendar")
@login_required
def disconnect_calendar(doctor_id):
    doctor = Doctor.query.get_or_404(doctor_id)
    doctor.google_calendar_enabled = False
    doctor.google_refresh_token = None
    doctor.google_access_token = None
    doctor.google_token_expiry = None
    doctor.google_calendar_id = "primary"
    db.session.commit()
    flash("Google Calendar disconnected successfully.", "info")
    return redirect(url_for("doctors.edit", doctor_id=doctor.id))

