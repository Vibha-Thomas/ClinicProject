from datetime import datetime, date
from app import db


class Visit(db.Model):
    __tablename__ = "visits"

    id = db.Column(db.Integer, primary_key=True)
    visit_id = db.Column(db.String(10), unique=True, nullable=False)
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id"), nullable=False)
    treatment_id = db.Column(db.Integer, db.ForeignKey("treatments.id"), nullable=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey("doctors.id"), nullable=True)
    date = db.Column(db.Date, default=date.today, nullable=False)

    # Full clinical record
    chief_complaint = db.Column(db.Text)       # Why patient came
    on_examination = db.Column(db.Text)        # Clinical exam findings
    diagnosis = db.Column(db.Text)
    treatment_plan = db.Column(db.Text)        # Planned treatment
    treatment_performed = db.Column(db.Text)   # What was done
    notes = db.Column(db.Text)

    next_appointment_date = db.Column(db.Date, nullable=True)

    cost = db.Column(db.Float, default=0.0)
    payment_method = db.Column(db.String(20), default="Cash")  # Cash/UPI/Card/Bank Transfer
    payment_status = db.Column(db.String(20), default="Paid")  # Paid/Pending

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_deleted = db.Column(db.Boolean, default=False)

    # Relationships
    patient = db.relationship("Patient", back_populates="visits")
    doctor = db.relationship("Doctor", back_populates="visits")
    prescriptions = db.relationship(
        "Prescription", backref="visit", lazy="dynamic", cascade="all, delete-orphan"
    )
    files = db.relationship(
        "FileUpload", backref="visit", lazy="dynamic",
        cascade="all, delete-orphan", foreign_keys="FileUpload.visit_id"
    )
    income_record = db.relationship("Income", backref="visit", uselist=False)

    def __repr__(self):
        return f"<Visit {self.visit_id}>"

    @staticmethod
    def generate_visit_id():
        last = Visit.query.order_by(Visit.id.desc()).first()
        num = (int(last.visit_id[1:]) + 1) if last else 1
        return f"V{num:04d}"
