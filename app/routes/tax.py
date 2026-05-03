from datetime import date
from flask import Blueprint, render_template, request
from flask_login import login_required
from sqlalchemy import func, extract
from app import db
from app.models.income import Income
from app.models.expense import Expense
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
import io
from flask import send_file

tax_bp = Blueprint("tax", __name__)


def _indian_tax(taxable_income: float) -> float:
    """New tax regime FY 2024-25 with 4% health & education cess."""
    slabs = [
        (300_000, 0.0),
        (600_000, 0.05),
        (900_000, 0.10),
        (1_200_000, 0.15),
        (1_500_000, 0.20),
        (float("inf"), 0.30),
    ]
    tax = 0.0
    prev = 0
    for limit, rate in slabs:
        if taxable_income <= prev:
            break
        tax += (min(taxable_income, limit) - prev) * rate
        prev = limit

    # Rebate u/s 87A (income ≤ ₹7 lakh)
    if taxable_income <= 700_000:
        tax = max(0.0, tax - 25_000)

    return round(tax * 1.04, 2)  # +4% cess


@tax_bp.route("/", methods=["GET"])
@login_required
def index():
    year = request.args.get("year", date.today().year, type=int)
    years = list(range(date.today().year - 2, date.today().year + 2))

    # ── Income split ──────────────────────────────────────────────────────────
    # Digital income (UPI / Card / Bank Transfer) — always taxable
    digital_income = db.session.query(func.sum(Income.amount)).filter(
        extract("year", Income.date) == year,
        Income.payment_method != "Cash",
    ).scalar() or 0.0

    # Cash income opted-in for tax by dentist
    opted_cash_income = db.session.query(func.sum(Income.amount)).filter(
        extract("year", Income.date) == year,
        Income.payment_method == "Cash",
        Income.include_in_tax == True,
    ).scalar() or 0.0

    # Cash income excluded (for reference only)
    excluded_cash = db.session.query(func.sum(Income.amount)).filter(
        extract("year", Income.date) == year,
        Income.payment_method == "Cash",
        Income.include_in_tax == False,
    ).scalar() or 0.0

    # All expenses are deductible regardless of payment method
    total_expenses = db.session.query(func.sum(Expense.amount)).filter(
        extract("year", Expense.date) == year,
    ).scalar() or 0.0

    taxable_income = max(0.0, digital_income + opted_cash_income - total_expenses)
    estimated_tax = _indian_tax(taxable_income)
    after_tax = (digital_income + opted_cash_income) - total_expenses - estimated_tax

    # Monthly breakdown
    monthly = []
    for m in range(1, 13):
        inc = db.session.query(func.sum(Income.amount)).filter(
            extract("month", Income.date) == m,
            extract("year", Income.date) == year,
            db.or_(Income.payment_method != "Cash", Income.include_in_tax == True),
        ).scalar() or 0.0
        exp = db.session.query(func.sum(Expense.amount)).filter(
            extract("month", Expense.date) == m,
            extract("year", Expense.date) == year,
        ).scalar() or 0.0
        monthly.append({"month_num": m, "income": round(inc, 2), "expenses": round(exp, 2), "profit": round(inc - exp, 2)})

    return render_template(
        "clinic/tax.html",
        year=year,
        years=years,
        digital_income=round(digital_income, 2),
        opted_cash_income=round(opted_cash_income, 2),
        excluded_cash=round(excluded_cash, 2),
        total_expenses=round(total_expenses, 2),
        taxable_income=round(taxable_income, 2),
        estimated_tax=estimated_tax,
        after_tax=round(after_tax, 2),
        monthly=monthly,
        annual_income=round(digital_income + opted_cash_income, 2),
        clinic_expenses=round(total_expenses, 2),
        net_profit=round(taxable_income, 2),
    )

@tax_bp.route("/export/pdf")
@login_required
def export_pdf():
    year = request.args.get("year", date.today().year, type=int)

    digital_income = db.session.query(func.sum(Income.amount)).filter(
        extract("year", Income.date) == year,
        Income.payment_method != "Cash",
    ).scalar() or 0.0

    opted_cash_income = db.session.query(func.sum(Income.amount)).filter(
        extract("year", Income.date) == year,
        Income.payment_method == "Cash",
        Income.include_in_tax == True,
    ).scalar() or 0.0

    total_expenses = db.session.query(func.sum(Expense.amount)).filter(
        extract("year", Expense.date) == year,
    ).scalar() or 0.0

    taxable_income = max(0.0, digital_income + opted_cash_income - total_expenses)
    estimated_tax = _indian_tax(taxable_income)
    after_tax = (digital_income + opted_cash_income) - total_expenses - estimated_tax

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=72, leftMargin=72, topMargin=72, bottomMargin=18)
    elements = []
    styles = getSampleStyleSheet()

    elements.append(Paragraph(f"Tax Report - Financial Year {year}", styles["Title"]))
    elements.append(Spacer(1, 12))
    
    elements.append(Paragraph("This report includes digital income and opted-in cash income for tax purposes.", styles["Normal"]))
    elements.append(Spacer(1, 24))

    data = [
        ["Category", "Amount (INR)"],
        ["Digital Income (UPI/Card/Bank)", f"{digital_income:,.2f}"],
        ["Opted-in Cash Income", f"{opted_cash_income:,.2f}"],
        ["Total Taxable Revenue", f"{(digital_income + opted_cash_income):,.2f}"],
        ["Total Deductible Expenses", f"{total_expenses:,.2f}"],
        ["Net Taxable Income", f"{taxable_income:,.2f}"],
        ["Estimated Income Tax", f"{estimated_tax:,.2f}"],
        ["Net Available After Tax", f"{after_tax:,.2f}"]
    ]

    t = Table(data, colWidths=[300, 150])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.grey),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
        ("ALIGN", (0, 0), (-1, -1), "LEFT"),
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 12),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 12),
        ("BACKGROUND", (0, 1), (-1, -1), colors.whitesmoke),
        ("GRID", (0, 0), (-1, -1), 1, colors.black),
        ("FONTNAME", (0, 3), (-1, 3), "Helvetica-Bold"),
        ("FONTNAME", (0, 5), (-1, 5), "Helvetica-Bold"),
        ("FONTNAME", (0, 7), (-1, 7), "Helvetica-Bold"),
    ]))
    
    elements.append(t)
    doc.build(elements)

    buffer.seek(0)
    return send_file(
        buffer,
        as_attachment=True,
        download_name=f"Tax_Report_{year}.pdf",
        mimetype="application/pdf"
    )
