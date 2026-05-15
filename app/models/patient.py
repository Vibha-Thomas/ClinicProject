from datetime import datetime, date
from app import db


class Patient(db.Model):
    __tablename__ = "patients"

    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.String(10), unique=True, nullable=False)  # e.g. P0001
    name = db.Column(db.String(100), nullable=False)
    age = db.Column(db.Integer)
    gender = db.Column(db.String(10))  # Male / Female / Other
    phone = db.Column(db.String(20), nullable=False)
    email = db.Column(db.String(120))
    address = db.Column(db.Text)
    medical_notes = db.Column(db.Text)
    allergies = db.Column(db.Text)
    first_visit_date = db.Column(db.Date, default=date.today)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    is_deleted = db.Column(db.Boolean, default=False)

    # Relationships
    visits = db.relationship("Visit", back_populates="patient", lazy="dynamic", cascade="all, delete-orphan")
    income_records = db.relationship("Income", backref="patient", lazy="dynamic")

    def __repr__(self):
        return f"<Patient {self.patient_id} {self.name}>"

    @property
    def total_visits(self):
        return self.visits.count()

    @property
    def last_visit(self):
        return self.visits.order_by(db.desc("date")).first()

    @staticmethod
    def generate_patient_id():
        last = Patient.query.order_by(Patient.id.desc()).first()
        if last:
            num = int(last.patient_id[1:]) + 1
        else:
            num = 1
        return f"P{num:04d}"
