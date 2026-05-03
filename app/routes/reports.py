import csv
import io
from datetime import date, datetime, timedelta
from calendar import month_name
from flask import Blueprint, render_template, request, Response, flash, redirect, url_for
from flask_login import login_required
from sqlalchemy import func, extract
from app import db
from app.models.income import Income
from app.models.expense import Expense
from app.models.visit import Visit
from app.models.patient import Patient
from app.models.treatment import Treatment

reports_bp = Blueprint("reports", __name__)


def _get_monthly_data(year):
    monthly = []
    for m in range(1, 13):
        inc = db.session.query(func.sum(Income.amount)).filter(
            extract("month", Income.date) == m,
            extract("year", Income.date) == year,
        ).scalar() or 0.0
        exp = db.session.query(func.sum(Expense.amount)).filter(
            extract("month", Expense.date) == m,
            extract("year", Expense.date) == year,
        ).scalar() or 0.0
        monthly.append({
            "month": month_name[m],
            "income": round(inc, 2),
            "expenses": round(exp, 2),
            "profit": round(inc - exp, 2),
        })
    return monthly


@reports_bp.route("/")
@login_required
def index():
    year = request.args.get("year", date.today().year, type=int)
    years = list(range(date.today().year - 2, date.today().year + 2))

    monthly_data = _get_monthly_data(year)

    annual_income = sum(r["income"] for r in monthly_data)
    annual_expenses = sum(r["expenses"] for r in monthly_data)
    annual_profit = annual_income - annual_expenses

    # Treatment frequency
    treatment_freq = (
        db.session.query(
            Treatment.name,
            func.count(Visit.id).label("count"),
        )
        .join(Visit, Visit.treatment_id == Treatment.id)
        .filter(extract("year", Visit.date) == year)
        .group_by(Treatment.name)
        .order_by(func.count(Visit.id).desc())
        .all()
    )

    # Top patients by visits
    top_patients = (
        db.session.query(
            Patient.name,
            Patient.patient_id,
            func.count(Visit.id).label("visit_count"),
        )
        .join(Visit, Visit.patient_id == Patient.id)
        .filter(extract("year", Visit.date) == year)
        .group_by(Patient.id)
        .order_by(func.count(Visit.id).desc())
        .limit(10)
        .all()
    )

    return render_template(
        "clinic/reports/index.html",
        year=year,
        years=years,
        monthly_data=monthly_data,
        annual_income=annual_income,
        annual_expenses=annual_expenses,
        annual_profit=annual_profit,
        treatment_freq=treatment_freq,
        top_patients=top_patients,
    )


@reports_bp.route("/export/income-csv")
@login_required
def export_income_csv():
    month = request.args.get("month", date.today().month, type=int)
    year = request.args.get("year", date.today().year, type=int)

    records = Income.query.filter(
        extract("month", Income.date) == month,
        extract("year", Income.date) == year,
    ).order_by(Income.date).all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Date", "Patient", "Treatment", "Amount", "Payment Method", "Notes"])
    for r in records:
        patient_name = r.patient.name if r.patient else "—"
        writer.writerow([r.date, patient_name, r.treatment_name, r.amount, r.payment_method, r.notes or ""])

    output.seek(0)
    return Response(
        output,
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename=income_{year}_{month:02d}.csv"},
    )


@reports_bp.route("/export/expenses-csv")
@login_required
def export_expenses_csv():
    month = request.args.get("month", date.today().month, type=int)
    year = request.args.get("year", date.today().year, type=int)

    records = Expense.query.filter(
        extract("month", Expense.date) == month,
        extract("year", Expense.date) == year,
    ).order_by(Expense.date).all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Date", "Category", "Description", "Amount"])
    for r in records:
        writer.writerow([r.date, r.category, r.description or "", r.amount])

    output.seek(0)
    return Response(
        output,
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename=expenses_{year}_{month:02d}.csv"},
    )


@reports_bp.route("/export/annual-csv")
@login_required
def export_annual_csv():
    year = request.args.get("year", date.today().year, type=int)
    monthly_data = _get_monthly_data(year)

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Month", "Income (₹)", "Expenses (₹)", "Net Profit (₹)"])
    for row in monthly_data:
        writer.writerow([row["month"], row["income"], row["expenses"], row["profit"]])

    output.seek(0)
    return Response(
        output,
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename=annual_report_{year}.csv"},
    )
