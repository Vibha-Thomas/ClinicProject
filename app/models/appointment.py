from datetime import datetime, date
from app import db

APPOINTMENT_STATUSES = ["Scheduled", "Completed", "Cancelled", "No Show"]

TIME_SLOTS = [
    "09:00 AM", "09:30 AM", "10:00 AM", "10:30 AM", "11:00 AM", "11:30 AM",
    "12:00 PM", "12:30 PM", "01:00 PM", "01:30 PM",
    "04:00 PM", "04:30 PM", "05:00 PM", "05:30 PM", "06:00 PM",
    "06:30 PM", "07:00 PM", "07:30 PM", "08:00 PM", "08:30 PM",
]


class Appointment(db.Model):
    __tablename__ = "appointments"

    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id"), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctors.id"), nullable=True)
    date = db.Column(db.Date, nullable=False)
    time = db.Column(db.String(15))               # e.g. "10:30 AM"
    reason = db.Column(db.String(255))
    notes = db.Column(db.Text)
    status = db.Column(db.String(20), default="Scheduled")
    notification_sent = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationship to patient
    patient = db.relationship("Patient", backref=db.backref("appointments", lazy="dynamic"))

    # Google Calendar Sync Fields
    google_event_id = db.Column(db.String(255))
    google_sync_status = db.Column(db.String(50), default="pending")  # 'pending', 'synced', 'error'
    google_sync_error = db.Column(db.Text)
    google_sync_retry_count = db.Column(db.Integer, default=0)

    def __repr__(self):
        return f"<Appointment {self.id} {self.date}>"

    @property
    def display_datetime(self):
        t = f" at {self.time}" if self.time else ""
        return f"{self.date.strftime('%d %b %Y')}{t}"


class PendingGoogleDeletion(db.Model):
    __tablename__ = "pending_google_deletions"

    id = db.Column(db.Integer, primary_key=True)
    google_event_id = db.Column(db.String(255), nullable=False)
    google_calendar_id = db.Column(db.String(255), nullable=False, default="primary")
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctors.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    doctor = db.relationship("Doctor", backref=db.backref("pending_deletions", lazy="dynamic"))

    def __repr__(self):
        return f"<PendingGoogleDeletion {self.google_event_id} for Doctor {self.doctor_id}>"

