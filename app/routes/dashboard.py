from datetime import date, timedelta
from calendar import month_name
from flask import Blueprint, render_template
from flask_login import login_required
from sqlalchemy import func, extract
from app import db
from app.models.patient import Patient
from app.models.visit import Visit
from app.models.income import Income
from app.models.expense import Expense
from app.models.appointment import Appointment

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
@login_required
def index():
    today = date.today()
    m, y = today.month, today.year

    # Overview stats
    total_patients = Patient.query.filter_by(is_active=True).count()
    
    todays_visits = Visit.query.filter_by(date=today).all()
    pending_appointments = Appointment.query.filter_by(status="Scheduled").count()

    todays_appointments = (
        Appointment.query.filter_by(date=today, status="Scheduled")
        .order_by(Appointment.time.asc())
        .all()
    )

    monthly_income = (
        db.session.query(func.sum(Income.amount)).filter(
            extract("month", Income.date) == m,
            extract("year", Income.date) == y,
        ).scalar() or 0.0
    )
    monthly_expenses = (
        db.session.query(func.sum(Expense.amount)).filter(
            extract("month", Expense.date) == m,
            extract("year", Expense.date) == y,
        ).scalar() or 0.0
    )
    net_profit = monthly_income - monthly_expenses

    # Recent visits (last 10)
    recent_visits = (
        Visit.query.order_by(Visit.date.desc(), Visit.created_at.desc()).limit(10).all()
    )

    # Recent patients (last 8)
    recent_patients = Patient.query.filter_by(is_active=True).order_by(
        Patient.created_at.desc()
    ).limit(8).all()

    # Upcoming appointments
    upcoming = (
        Appointment.query.filter(
            Appointment.date >= today, Appointment.status == "Scheduled"
        )
        .order_by(Appointment.date.asc(), Appointment.time.asc())
        .limit(5)
        .all()
    )

    # Last 6 months chart data
    chart_labels, chart_income, chart_expenses = [], [], []
    for i in range(5, -1, -1):
        target = date(y, m, 1) - timedelta(days=i * 30)
        cm, cy = target.month, target.year
        inc = (
            db.session.query(func.sum(Income.amount)).filter(
                extract("month", Income.date) == cm,
                extract("year", Income.date) == cy,
            ).scalar() or 0.0
        )
        exp = (
            db.session.query(func.sum(Expense.amount)).filter(
                extract("month", Expense.date) == cm,
                extract("year", Expense.date) == cy,
            ).scalar() or 0.0
        )
        chart_labels.append(month_name[cm][:3])
        chart_income.append(round(inc, 2))
        chart_expenses.append(round(exp, 2))

    # Treatment frequency
    from app.models.treatment import Treatment
    treatment_freq = (
        db.session.query(Treatment.name, func.count(Visit.id).label("cnt"))
        .join(Visit, Visit.treatment_id == Treatment.id)
        .group_by(Treatment.name)
        .order_by(func.count(Visit.id).desc())
        .limit(6)
        .all()
    )

    # Patient visits per month (last 6)
    visits_per_month = []
    for label in chart_labels:
        # reuse chart_labels indices
        pass
    visit_counts = []
    for i in range(5, -1, -1):
        target = date(y, m, 1) - timedelta(days=i * 30)
        cnt = (
            db.session.query(func.count(Visit.id)).filter(
                extract("month", Visit.date) == target.month,
                extract("year", Visit.date) == target.year,
            ).scalar() or 0
        )
        visit_counts.append(cnt)

    return render_template(
        "clinic/dashboard.html",
        today=today,
        todays_visits=todays_visits,
        pending_appointments=pending_appointments,
        total_patients=total_patients,
        todays_appointments=todays_appointments,
        monthly_income=monthly_income,
        monthly_expenses=monthly_expenses,
        net_profit=net_profit,
        recent_visits=recent_visits,
        recent_patients=recent_patients,
        upcoming=upcoming,
        chart_labels=chart_labels,
        chart_income=chart_income,
        chart_expenses=chart_expenses,
        visit_counts=visit_counts,
        treat_labels=[t[0] for t in treatment_freq],
        treat_counts=[t[1] for t in treatment_freq],
    )
