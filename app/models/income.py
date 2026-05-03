from datetime import datetime, date
from app import db

PAYMENT_METHODS = ["Cash", "UPI", "Card", "Bank Transfer"]


class Income(db.Model):
    __tablename__ = "income"

    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date, default=date.today, nullable=False)
    patient_id = db.Column(db.Integer, db.ForeignKey("patients.id"), nullable=True)
    visit_id = db.Column(db.Integer, db.ForeignKey("visits.id"), nullable=True)
    treatment_name = db.Column(db.String(150))
    amount = db.Column(db.Float, nullable=False)
    payment_method = db.Column(db.String(20), default="Cash")
    # Tax reporting: Cash defaults False, all digital defaults True
    include_in_tax = db.Column(db.Boolean, default=True)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<Income {self.amount} on {self.date}>"

    @staticmethod
    def tax_default_for(payment_method: str) -> bool:
        """Cash income is excluded from tax by default; digital is included."""
        return payment_method.lower() != "cash"
