"""
Notification service — WhatsApp (Twilio) and Email (SMTP).
All sends are best-effort: errors are logged, not raised.
"""
import logging
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

logger = logging.getLogger(__name__)


def _get_cfg():
    from flask import current_app
    return current_app.config


# ─── WhatsApp ────────────────────────────────────────────────────────────────

def send_whatsapp(message: str) -> bool:
    """Send a WhatsApp message to the dentist via Twilio."""
    cfg = _get_cfg()
    sid = cfg.get("TWILIO_ACCOUNT_SID", "")
    token = cfg.get("TWILIO_AUTH_TOKEN", "")
    from_num = cfg.get("TWILIO_WHATSAPP_FROM", "")
    to_num = cfg.get("DENTIST_WHATSAPP", "")

    if not all([sid, token, from_num, to_num]):
        logger.debug("WhatsApp not configured — skipping notification.")
        return False

    try:
        from twilio.rest import Client  # type: ignore
        client = Client(sid, token)
        client.messages.create(from_=from_num, body=message, to=to_num)
        logger.info("WhatsApp notification sent.")
        return True
    except ImportError:
        logger.warning("Twilio library not installed. Run: pip install twilio")
        return False
    except Exception as e:
        logger.error(f"WhatsApp send failed: {e}")
        return False


def notify_appointment_created(appointment) -> bool:
    """WhatsApp alert when a new appointment is scheduled."""
    patient_name = appointment.patient.name if appointment.patient else "Unknown"
    date_str = appointment.date.strftime("%d %B %Y") if appointment.date else "—"
    time_str = appointment.time or "—"
    doctor_name = appointment.doctor.name if appointment.doctor else "—"

    msg = (
        f"*New Appointment — Maruthi Dental Clinic*\n\n"
        f"Patient: {patient_name}\n"
        f"Date: {date_str}\n"
        f"Time: {time_str}\n"
        f"Doctor: {doctor_name}\n"
        f"Reason: {appointment.reason or '—'}"
    )
    return send_whatsapp(msg)


# ─── Email ────────────────────────────────────────────────────────────────────

def send_email(subject: str, body_html: str) -> bool:
    """Send an HTML email to the dentist."""
    cfg = _get_cfg()
    host = cfg.get("SMTP_HOST", "smtp.gmail.com")
    port = cfg.get("SMTP_PORT", 587)
    user = cfg.get("SMTP_USER", "")
    password = cfg.get("SMTP_PASSWORD", "")
    to_addr = cfg.get("DENTIST_EMAIL", "")

    if not all([user, password, to_addr]):
        logger.debug("Email not configured — skipping.")
        return False

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = f"Maruthi Dental Clinic <{user}>"
        msg["To"] = to_addr
        msg.attach(MIMEText(body_html, "html", "utf-8"))

        with smtplib.SMTP(host, port) as server:
            server.ehlo()
            server.starttls()
            server.login(user, password)
            server.sendmail(user, to_addr, msg.as_string())

        logger.info(f"Email sent: {subject}")
        return True
    except Exception as e:
        logger.error(f"Email send failed: {e}")
        return False


def email_appointment_created(appointment) -> bool:
    patient_name = appointment.patient.name if appointment.patient else "Unknown"
    date_str = appointment.date.strftime("%d %B %Y") if appointment.date else "—"
    time_str = appointment.time or "—"

    subject = f"New Appointment: {patient_name} on {date_str}"
    body = f"""
    <html><body style="font-family:sans-serif;max-width:480px;margin:auto;padding:20px">
      <h2 style="color:#0d9488">New Appointment Scheduled</h2>
      <table style="width:100%;border-collapse:collapse">
        <tr><td style="padding:8px;color:#555">Patient</td><td style="padding:8px;font-weight:bold">{patient_name}</td></tr>
        <tr><td style="padding:8px;color:#555">Date</td><td style="padding:8px;font-weight:bold">{date_str}</td></tr>
        <tr><td style="padding:8px;color:#555">Time</td><td style="padding:8px;font-weight:bold">{time_str}</td></tr>
        <tr><td style="padding:8px;color:#555">Reason</td><td style="padding:8px">{appointment.reason or '—'}</td></tr>
      </table>
      <p style="color:#888;font-size:12px;margin-top:20px">Maruthi Dental Clinic — Internal Dashboard</p>
    </body></html>
    """
    return send_email(subject, body)


def email_todays_appointments(appointments: list) -> bool:
    if not appointments:
        return False
    rows = ""
    for a in appointments:
        rows += f"<tr><td style='padding:6px'>{a.time or '—'}</td><td style='padding:6px'>{a.patient.name}</td><td style='padding:6px'>{a.reason or '—'}</td></tr>"

    from datetime import date
    subject = f"Today's Appointments — {date.today().strftime('%d %B %Y')}"
    body = f"""
    <html><body style="font-family:sans-serif;max-width:600px;margin:auto;padding:20px">
      <h2 style="color:#0d9488">Today's Appointments</h2>
      <table style="width:100%;border-collapse:collapse;border:1px solid #e5e7eb">
        <thead><tr style="background:#f9fafb">
          <th style="padding:8px;text-align:left">Time</th>
          <th style="padding:8px;text-align:left">Patient</th>
          <th style="padding:8px;text-align:left">Reason</th>
        </tr></thead>
        <tbody>{rows}</tbody>
      </table>
    </body></html>
    """
    return send_email(subject, body)
