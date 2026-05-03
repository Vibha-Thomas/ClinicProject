from datetime import datetime
from app import db


class Treatment(db.Model):
    __tablename__ = "treatments"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    default_price = db.Column(db.Float, default=0.0)
    category = db.Column(db.String(50))
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    visits = db.relationship("Visit", backref="treatment_type", lazy="dynamic")

    def __repr__(self):
        return f"<Treatment {self.name}>"
