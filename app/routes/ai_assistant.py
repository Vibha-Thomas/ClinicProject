from flask import Blueprint, render_template, request, jsonify, current_app
from flask_login import login_required
from app.models.patient import Patient
from app.models.visit import Visit
from app.services.ai_service import summarise_patient, is_ai_available

ai_bp = Blueprint("ai", __name__)


@ai_bp.route("/")
@login_required
def index():
    patients = Patient.query.filter_by(is_active=True).order_by(Patient.name).all()
    ai_on = is_ai_available()
    return render_template("clinic/ai_assistant.html", patients=patients, ai_available=ai_on)


@ai_bp.route("/summarise/<int:patient_id>", methods=["POST"])
@login_required
def summarise(patient_id):
    patient = Patient.query.get_or_404(patient_id)
    visits = patient.visits.order_by(Visit.date.desc()).all()

    if not visits:
        return jsonify({"success": False, "error": "No visit records found for this patient."})

    result = summarise_patient(patient, visits)
    return jsonify(result)
