from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required
from app import db
from app.models.treatment import Treatment

treatments_bp = Blueprint("treatments", __name__)


@treatments_bp.route("/")
@login_required
def index():
    treatments = Treatment.query.filter_by(is_active=True).order_by(Treatment.name).all()
    return render_template("clinic/treatments/index.html", treatments=treatments)


@treatments_bp.route("/new", methods=["GET", "POST"])
@login_required
def new():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        if not name:
            flash("Treatment name is required.", "error")
            return render_template("clinic/treatments/form.html", treatment=None)
        try:
            price = float(request.form.get("default_price", 0))
        except ValueError:
            price = 0.0

        treatment = Treatment(
            name=name,
            description=request.form.get("description", "").strip(),
            default_price=price,
            category=request.form.get("category", "General"),
        )
        db.session.add(treatment)
        db.session.commit()
        flash(f"Treatment '{name}' added.", "success")
        return redirect(url_for("treatments.index"))

    return render_template("clinic/treatments/form.html", treatment=None)


@treatments_bp.route("/<int:treatment_id>/edit", methods=["GET", "POST"])
@login_required
def edit(treatment_id):
    treatment = Treatment.query.get_or_404(treatment_id)

    if request.method == "POST":
        treatment.name = request.form.get("name", "").strip()
        treatment.description = request.form.get("description", "").strip()
        treatment.category = request.form.get("category", "General")
        try:
            treatment.default_price = float(request.form.get("default_price", 0))
        except ValueError:
            treatment.default_price = 0.0
        db.session.commit()
        flash("Treatment updated.", "success")
        return redirect(url_for("treatments.index"))

    return render_template("clinic/treatments/form.html", treatment=treatment)


@treatments_bp.route("/<int:treatment_id>/delete", methods=["POST"])
@login_required
def delete(treatment_id):
    treatment = Treatment.query.get_or_404(treatment_id)
    treatment.is_active = False
    db.session.commit()
    flash("Treatment archived.", "info")
    return redirect(url_for("treatments.index"))
