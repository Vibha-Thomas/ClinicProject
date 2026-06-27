import os
import base64
from datetime import datetime, time, timedelta
from flask import current_app
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from app.services.crypto_service import decrypt_token, encrypt_token

def get_oauth_config():
    """Retrieve Google OAuth configuration dynamically from environment or app config."""
    client_id = os.environ.get("GOOGLE_CLIENT_ID") or current_app.config.get("GOOGLE_CLIENT_ID")
    client_secret = os.environ.get("GOOGLE_CLIENT_SECRET") or current_app.config.get("GOOGLE_CLIENT_SECRET")
    if not client_id or not client_secret:
        return None
    return {
        "web": {
            "client_id": client_id,
            "client_secret": client_secret,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs"
        }
    }

def get_doctor_credentials(doctor):
    """Retrieve decrypted credentials and refresh them if expired."""
    if not doctor.google_refresh_token:
        return None
        
    client_config = get_oauth_config()
    if not client_config:
        return None
        
    access_token = decrypt_token(doctor.google_access_token)
    refresh_token = decrypt_token(doctor.google_refresh_token)
    
    creds = Credentials(
        token=access_token,
        refresh_token=refresh_token,
        token_uri=client_config["web"]["token_uri"],
        client_id=client_config["web"]["client_id"],
        client_secret=client_config["web"]["client_secret"],
        expiry=doctor.google_token_expiry
    )
    
    if creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
            # Save refreshed credentials
            doctor.google_access_token = encrypt_token(creds.token)
            if creds.expiry:
                doctor.google_token_expiry = creds.expiry
            from app import db
            db.session.commit()
        except Exception as e:
            current_app.logger.error("Failed to refresh Google token for doctor %s: %s", doctor.id, e)
            return None
            
    return creds

def get_calendar_service(doctor):
    """Construct a Google Calendar service client."""
    creds = get_doctor_credentials(doctor)
    if not creds:
        return None
    try:
        return build("calendar", "v3", credentials=creds)
    except Exception as e:
        current_app.logger.error("Failed to build Google Calendar service for doctor %s: %s", doctor.id, e)
        return None

def sync_appointment_to_google(appointment):
    """Sync an individual appointment to the doctor's Google Calendar."""
    doctor = appointment.doctor
    if not doctor or not doctor.google_calendar_enabled:
        appointment.google_sync_status = "skipped"
        return True

    service = get_calendar_service(doctor)
    if not service:
        appointment.google_sync_status = "error"
        appointment.google_sync_error = "Could not authorize or refresh token."
        return False

    # Format the local time (Asia/Kolkata UTC+05:30)
    try:
        if appointment.time:
            # Parse '10:30 AM'
            dt_obj = datetime.strptime(f"{appointment.date} {appointment.time}", "%Y-%m-%d %I:%M %p")
        else:
            dt_obj = datetime.combine(appointment.date, time(9, 0))
    except Exception as e:
        appointment.google_sync_status = "error"
        appointment.google_sync_error = f"Failed to parse time: {str(e)}"
        return False

    start_iso = dt_obj.isoformat() + "+05:30"
    end_iso = (dt_obj + timedelta(minutes=30)).isoformat() + "+05:30"

    patient_name = appointment.patient.name if appointment.patient else "Unknown"
    reason = appointment.reason or "No reason provided"
    notes = appointment.notes or ""
    status = appointment.status or "Scheduled"

    summary = f"Appointment: {patient_name}"
    if status == "Cancelled":
        summary = f"[CANCELLED] {summary}"
    elif status == "Completed":
        summary = f"[COMPLETED] {summary}"
    elif status == "No Show":
        summary = f"[NO SHOW] {summary}"

    description = (
        f"Patient: {patient_name}\n"
        f"Reason: {reason}\n"
        f"Notes: {notes}\n"
        f"Status: {status}\n"
        f"Clinic: {current_app.config.get('CLINIC_NAME', 'Maruthi Dental Clinic')}\n"
        f"Phone: {current_app.config.get('CLINIC_PHONE', '')}"
    )

    event_body = {
        "summary": summary,
        "description": description,
        "start": {
            "dateTime": start_iso,
            "timeZone": "Asia/Kolkata"
        },
        "end": {
            "dateTime": end_iso,
            "timeZone": "Asia/Kolkata"
        }
    }

    try:
        from googleapiclient.errors import HttpError
        if appointment.google_event_id:
            try:
                # Update existing event
                service.events().update(
                    calendarId=doctor.google_calendar_id or "primary",
                    eventId=appointment.google_event_id,
                    body=event_body
                ).execute()
            except HttpError as err:
                if err.resp.status in [404, 410]:
                    # Event deleted from Google, recreate it
                    current_app.logger.info("Event %s not found on Google, recreating", appointment.google_event_id)
                    evt = service.events().insert(
                        calendarId=doctor.google_calendar_id or "primary",
                        body=event_body
                    ).execute()
                    appointment.google_event_id = evt.get("id")
                else:
                    raise err
        else:
            # Create a new event
            evt = service.events().insert(
                calendarId=doctor.google_calendar_id or "primary",
                body=event_body
            ).execute()
            appointment.google_event_id = evt.get("id")

        appointment.google_sync_status = "synced"
        appointment.google_sync_error = None
        appointment.google_sync_retry_count = 0
        return True

    except Exception as e:
        appointment.google_sync_status = "error"
        appointment.google_sync_error = str(e)
        appointment.google_sync_retry_count += 1
        current_app.logger.error("Failed to sync appointment %s to Google: %s", appointment.id, e)
        return False

def delete_appointment_from_google(google_event_id, doctor, calendar_id="primary"):
    """Delete an event from the doctor's Google Calendar."""
    if not doctor or not doctor.google_calendar_enabled:
        return True
        
    service = get_calendar_service(doctor)
    if not service:
        return False
        
    try:
        from googleapiclient.errors import HttpError
        service.events().delete(
            calendarId=calendar_id or "primary",
            eventId=google_event_id
        ).execute()
        return True
    except HttpError as err:
        if err.resp.status in [404, 410]:
            # Event already deleted
            return True
        current_app.logger.error("Failed to delete event %s: %s", google_event_id, err)
        return False
    except Exception as e:
        current_app.logger.error("Failed to delete event %s: %s", google_event_id, e)
        return False

def run_sync_worker(app):
    """Worker job triggered periodically by APScheduler to process sync queues."""
    with app.app_context():
        from app.models.appointment import Appointment, PendingGoogleDeletion
        from app.models.doctor import Doctor
        from app import db

        # 1. Process Pending Deletions
        deletions = PendingGoogleDeletion.query.all()
        for deletion in deletions:
            doctor = Doctor.query.get(deletion.doctor_id)
            if not doctor:
                db.session.delete(deletion)
                db.session.commit()
                continue
            
            success = delete_appointment_from_google(
                google_event_id=deletion.google_event_id,
                doctor=doctor,
                calendar_id=deletion.google_calendar_id
            )
            if success:
                db.session.delete(deletion)
                db.session.commit()

        # 2. Process Pending/Error Synced Appointments
        pending_appointments = (
            Appointment.query
            .join(Doctor, Appointment.doctor_id == Doctor.id)
            .filter(Doctor.google_calendar_enabled == True)
            .filter(Appointment.google_sync_status == "pending")
            .filter(Appointment.google_sync_retry_count < 5)
            .all()
        )

        for appointment in pending_appointments:
            sync_appointment_to_google(appointment)
            db.session.commit()
