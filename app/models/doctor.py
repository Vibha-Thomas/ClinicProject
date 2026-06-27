from datetime import datetime
from app import db


class Doctor(db.Model):
    __tablename__ = "doctors"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    specialization = db.Column(db.String(100), default="General Dentist")
    phone = db.Column(db.String(20))
    is_default = db.Column(db.Boolean, default=False)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Google Calendar integration columns
    google_calendar_enabled = db.Column(db.Boolean, default=False)
    google_calendar_id = db.Column(db.String(255), default="primary")
    google_refresh_token = db.Column(db.Text)
    google_access_token = db.Column(db.Text)
    google_token_expiry = db.Column(db.DateTime)

    visits = db.relationship("Visit", back_populates="doctor", lazy="dynamic")
    appointments = db.relationship("Appointment", backref="doctor", lazy="dynamic")


    def __repr__(self):
        return f"<Doctor {self.name}>"
