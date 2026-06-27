from datetime import datetime
from app import db


class AuditLog(db.Model):
    """Immutable audit trail for all write operations in the clinic system."""
    __tablename__ = "audit_logs"

    id = db.Column(db.Integer, primary_key=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False, index=True)
    user = db.Column(db.String(80), nullable=False, index=True)
    action = db.Column(db.String(80), nullable=False, index=True)
    # e.g. "patient.edit", "visit.create", "file.upload", "auth.login"
    entity_type = db.Column(db.String(50))   # "patient", "visit", "patient_file", etc.
    entity_id = db.Column(db.Integer)
    entity_name = db.Column(db.String(255))  # human-readable identifier
    details = db.Column(db.Text)             # free-text or JSON context
    ip_address = db.Column(db.String(45))    # IPv4 or IPv6

    def __repr__(self):
        return f"<AuditLog {self.action} by {self.user} at {self.timestamp}>"
