import os
from app import create_app, db
from app.models.user import User
from app.models.patient import Patient
from app.models.visit import Visit
from app.models.prescription import Prescription
from app.models.treatment import Treatment
from app.models.income import Income
from app.models.expense import Expense
from app.models.appointment import Appointment

app = create_app(os.environ.get("FLASK_ENV", "default"))


@app.shell_context_processor
def make_shell_context():
    return dict(
        db=db,
        User=User,
        Patient=Patient,
        Visit=Visit,
        Prescription=Prescription,
        Treatment=Treatment,
        Income=Income,
        Expense=Expense,
        Appointment=Appointment,
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
