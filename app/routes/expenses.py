from datetime import date, datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required
from sqlalchemy import extract
from app import db
from app.models.expense import Expense, EXPENSE_CATEGORIES

expenses_bp = Blueprint("expenses", __name__)


@expenses_bp.route("/")
@login_required
def index():
    month = request.args.get("month", date.today().month, type=int)
    year = request.args.get("year", date.today().year, type=int)

    records = Expense.query.filter(
        extract("month", Expense.date) == month,
        extract("year", Expense.date) == year,
    ).order_by(Expense.date.desc()).all()

    total = sum(r.amount for r in records)

    # Category totals
    category_totals = {}
    for r in records:
        category_totals[r.category] = category_totals.get(r.category, 0) + r.amount

    years = list(range(date.today().year - 2, date.today().year + 2))
    months = [(i, datetime(2000, i, 1).strftime("%B")) for i in range(1, 13)]

    return render_template(
        "clinic/expenses/index.html",
        records=records,
        total=total,
        category_totals=category_totals,
        month=month,
        year=year,
        years=years,
        months=months,
        categories=EXPENSE_CATEGORIES,
    )


@expenses_bp.route("/new", methods=["GET", "POST"])
@login_required
def new():
    if request.method == "POST":
        try:
            amount = float(request.form.get("amount", 0))
        except ValueError:
            amount = 0.0

        date_str = request.form.get("date") or str(date.today())
        try:
            exp_date = datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError:
            exp_date = date.today()

        expense = Expense(
            date=exp_date,
            category=request.form.get("category", "Other"),
            description=request.form.get("description", "").strip(),
            amount=amount,
        )
        db.session.add(expense)
        db.session.commit()
        flash("Expense recorded.", "success")
        return redirect(url_for("expenses.index"))

    return render_template(
        "clinic/expenses/form.html",
        categories=EXPENSE_CATEGORIES,
        today=str(date.today()),
    )


@expenses_bp.route("/<int:expense_id>/delete", methods=["POST"])
@login_required
def delete(expense_id):
    record = Expense.query.get_or_404(expense_id)
    db.session.delete(record)
    db.session.commit()
    flash("Expense deleted.", "info")
    return redirect(url_for("expenses.index"))
