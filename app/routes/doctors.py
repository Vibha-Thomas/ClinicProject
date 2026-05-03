from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required
from app import db
from app.models.doctor import Doctor

doctors_bp = Blueprint("doctors", __name__)


@doctors_bp.route("/")
@login_required
def index():
    doctors = Doctor.query.filter_by(is_active=True).order_by(Doctor.is_default.desc(), Doctor.name).all()
    return render_template("clinic/doctors/index.html", doctors=doctors)


@doctors_bp.route("/new", methods=["GET", "POST"])
@login_required
def new():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        if not name:
            flash("Doctor name is required.", "error")
            return render_template("clinic/doctors/form.html", doctor=None)

        doctor = Doctor(
            name=name,
            specialization=request.form.get("specialization", "General Dentist").strip(),
            phone=request.form.get("phone", "").strip(),
        )
        db.session.add(doctor)
        db.session.commit()
        flash(f"Dr. {doctor.name} added successfully.", "success")
        return redirect(url_for("doctors.index"))

    return render_template("clinic/doctors/form.html", doctor=None)


@doctors_bp.route("/<int:doctor_id>/edit", methods=["GET", "POST"])
@login_required
def edit(doctor_id):
    doctor = Doctor.query.get_or_404(doctor_id)

    if request.method == "POST":
        doctor.name = request.form.get("name", "").strip()
        doctor.specialization = request.form.get("specialization", "").strip()
        doctor.phone = request.form.get("phone", "").strip()
        db.session.commit()
        flash("Doctor updated.", "success")
        return redirect(url_for("doctors.index"))

    return render_template("clinic/doctors/form.html", doctor=doctor)


@doctors_bp.route("/<int:doctor_id>/delete", methods=["POST"])
@login_required
def delete(doctor_id):
    doctor = Doctor.query.get_or_404(doctor_id)
    if doctor.is_default:
        flash("Cannot remove the default doctor.", "error")
    else:
        doctor.is_active = False
        db.session.commit()
        flash(f"{doctor.name} removed.", "info")
    return redirect(url_for("doctors.index"))


@doctors_bp.route("/api")
@login_required
def api_list():
    doctors = Doctor.query.filter_by(is_active=True).order_by(Doctor.name).all()
    return jsonify([
        {"id": d.id, "name": d.name, "specialization": d.specialization}
        for d in doctors
    ])
