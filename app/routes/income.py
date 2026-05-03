from datetime import date, datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required
from sqlalchemy import func, extract
from app import db
from app.models.income import Income, PAYMENT_METHODS
from app.models.patient import Patient

income_bp = Blueprint("income", __name__)


@income_bp.route("/")
@login_required
def index():
    month = request.args.get("month", date.today().month, type=int)
    year = request.args.get("year", date.today().year, type=int)

    records = Income.query.filter(
        extract("month", Income.date) == month,
        extract("year", Income.date) == year,
    ).order_by(Income.date.desc()).all()

    total = sum(r.amount for r in records)
    cash_total = sum(r.amount for r in records if r.payment_method == "Cash")
    digital_total = total - cash_total

    years = list(range(date.today().year - 2, date.today().year + 2))
    months = [(i, datetime(2000, i, 1).strftime("%B")) for i in range(1, 13)]

    return render_template(
        "clinic/income/index.html",
        records=records, total=total,
        cash_total=cash_total, digital_total=digital_total,
        month=month, year=year, years=years, months=months,
    )


@income_bp.route("/new", methods=["GET", "POST"])
@login_required
def new():
    patients = Patient.query.filter_by(is_active=True).order_by(Patient.name).all()

    if request.method == "POST":
        try:
            amount = float(request.form.get("amount", 0))
        except ValueError:
            amount = 0.0

        date_str = request.form.get("date") or str(date.today())
        try:
            income_date = datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError:
            income_date = date.today()

        payment_method = request.form.get("payment_method", "Cash")
        include_in_tax = Income.tax_default_for(payment_method)
        # Allow manual override
        if request.form.get("include_in_tax") == "1":
            include_in_tax = True

        income = Income(
            date=income_date,
            patient_id=request.form.get("patient_id") or None,
            treatment_name=request.form.get("treatment_name", "").strip(),
            amount=amount,
            payment_method=payment_method,
            include_in_tax=include_in_tax,
            notes=request.form.get("notes", "").strip(),
        )
        db.session.add(income)
        db.session.commit()
        flash("Income record added.", "success")
        return redirect(url_for("income.index"))

    return render_template(
        "clinic/income/form.html",
        patients=patients,
        payment_methods=PAYMENT_METHODS,
        today=str(date.today()),
    )


@income_bp.route("/<int:income_id>/toggle-tax", methods=["POST"])
@login_required
def toggle_tax(income_id):
    record = Income.query.get_or_404(income_id)
    record.include_in_tax = not record.include_in_tax
    db.session.commit()
    status = "included" if record.include_in_tax else "excluded"
    flash(f"Income {status} from tax reporting.", "success")
    return redirect(request.referrer or url_for("income.index"))


@income_bp.route("/<int:income_id>/delete", methods=["POST"])
@login_required
def delete(income_id):
    record = Income.query.get_or_404(income_id)
    db.session.delete(record)
    db.session.commit()
    flash("Income record deleted.", "info")
    return redirect(url_for("income.index"))
