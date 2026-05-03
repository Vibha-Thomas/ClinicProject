"""
AI patient history summariser using the Gemini API.
Only runs when GEMINI_API_KEY is configured.
"""
import logging

logger = logging.getLogger(__name__)


def _get_cfg():
    from flask import current_app
    return current_app.config


def is_ai_available() -> bool:
    cfg = _get_cfg()
    return bool(cfg.get("GEMINI_API_KEY", ""))


def summarise_patient(patient, visits: list) -> dict:
    """
    Generate an AI summary of a patient's dental history.
    Returns {"success": bool, "summary": str, "error": str|None}
    """
    cfg = _get_cfg()
    api_key = cfg.get("GEMINI_API_KEY", "")
    model = cfg.get("GEMINI_MODEL", "gemini-2.5-flash")

    if not api_key:
        return {"success": False, "summary": "", "error": "Gemini API key not configured."}

    # Build context from patient data
    context_parts = [
        f"Patient: {patient.name}",
        f"Age: {patient.age or 'Unknown'}, Gender: {patient.gender or 'Unknown'}",
        f"Allergies: {patient.allergies or 'None known'}",
        f"Medical History: {patient.medical_notes or 'None'}",
        f"Total visits: {len(visits)}",
        "",
        "Visit History:",
    ]

    for v in visits:
        context_parts.append(f"\n--- Visit {v.visit_id} ({v.date}) ---")
        if v.chief_complaint:
            context_parts.append(f"  Chief Complaint: {v.chief_complaint}")
        if v.on_examination:
            context_parts.append(f"  On Examination: {v.on_examination}")
        if v.diagnosis:
            context_parts.append(f"  Diagnosis: {v.diagnosis}")
        if v.treatment_performed:
            context_parts.append(f"  Treatment: {v.treatment_performed}")
        if v.treatment_plan:
            context_parts.append(f"  Treatment Plan: {v.treatment_plan}")
        if v.notes:
            context_parts.append(f"  Notes: {v.notes}")

        # Prescriptions
        rxs = v.prescriptions.all()
        if rxs:
            meds = ", ".join(
                f"{rx.medicine_name} {rx.dosage} ({rx.frequency})" for rx in rxs
            )
            context_parts.append(f"  Medications: {meds}")

        if v.next_appointment_date:
            context_parts.append(f"  Follow-up: {v.next_appointment_date}")

    prompt_context = "\n".join(context_parts)

    system_msg = (
        "You are a dental assistant helping a dentist understand a patient's history. "
        "Summarise concisely in clear bullet points: "
        "(1) Why the patient visits, (2) Key diagnoses, (3) Treatments performed, "
        "(4) Recurring medications, (5) Pending follow-ups or treatment plans. "
        "Be brief, clinical, and factual. Use plain text, no markdown."
    )

    try:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=model,
            contents=prompt_context,
            config=types.GenerateContentConfig(
                system_instruction=system_msg,
                temperature=0.3,
                max_output_tokens=600,
            )
        )
        summary = response.text.strip()
        return {"success": True, "summary": summary, "error": None}

    except ImportError:
        return {
            "success": False,
            "summary": "",
            "error": "Google GenAI library not installed. Run: pip install google-genai",
        }
    except Exception as e:
        logger.error(f"AI summary failed: {e}")
        return {"success": False, "summary": "", "error": str(e)}
