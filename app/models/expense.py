from datetime import datetime, date
from app import db

EXPENSE_CATEGORIES = [
    "Clinic Rent",
    "Dental Materials",
    "Staff Salary",
    "Electricity",
    "Equipment",
    "Medicine Stock",
    "Maintenance",
    "Marketing",
    "Other",
]


class Expense(db.Model):
    __tablename__ = "expenses"

    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date, default=date.today, nullable=False)
    category = db.Column(db.String(50), nullable=False)
    description = db.Column(db.String(255))
    amount = db.Column(db.Float, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<Expense {self.category} {self.amount}>"
