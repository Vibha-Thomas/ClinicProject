from datetime import datetime
from app import db


class Prescription(db.Model):
    __tablename__ = "prescriptions"

    id = db.Column(db.Integer, primary_key=True)
    visit_id = db.Column(db.Integer, db.ForeignKey("visits.id"), nullable=False)
    medicine_name = db.Column(db.String(150), nullable=False)
    dosage = db.Column(db.String(100))       # e.g. "500mg"
    frequency = db.Column(db.String(100))    # e.g. "Twice daily"
    duration = db.Column(db.String(100))     # e.g. "5 days"
    instructions = db.Column(db.Text)        # e.g. "Take after meals"
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<Prescription {self.medicine_name}>"
