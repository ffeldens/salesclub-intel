"""Dashboard and analytics API routes."""

from datetime import datetime, timedelta
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database import get_db
from app.auth import get_current_user
from app.models.models import Client, Report, CostLog, User, ReportStatusEnum
from app.models.schemas import DashboardStats, ClientCostSummary
from app.config import get_settings

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])
settings = get_settings()


@router.get("/stats", response_model=DashboardStats)
def get_dashboard_stats(
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    # General counts
    total_clients = db.query(Client).count()
    active_clients = db.query(Client).filter(Client.is_active == True).count()
    total_reports = db.query(Report).filter(
        Report.status.in_([ReportStatusEnum.COMPLETED, ReportStatusEnum.SENT])
    ).count()

    # Cost totals
    total_cost = db.query(func.coalesce(func.sum(CostLog.cost_usd), 0.0)).scalar()

    # Monthly average (last 6 months)
    six_months_ago = datetime.utcnow() - timedelta(days=180)
    recent_cost = db.query(func.coalesce(func.sum(CostLog.cost_usd), 0.0)).filter(
        CostLog.created_at >= six_months_ago
    ).scalar()
    monthly_avg = float(recent_cost) / 6 if recent_cost else 0.0

    # Reports this month
    month_start = datetime.utcnow().replace(day=1, hour=0, minute=0, second=0)
    reports_this_month = db.query(Report).filter(
        Report.created_at >= month_start,
        Report.status.in_([ReportStatusEnum.COMPLETED, ReportStatusEnum.SENT]),
    ).count()

    # Per-client cost breakdown
    clients = db.query(Client).order_by(Client.company_name).all()
    client_costs = []
    for client in clients:
        client_total = db.query(func.coalesce(func.sum(CostLog.cost_usd), 0.0)).filter(
            CostLog.client_id == client.id
        ).scalar()
        client_reports = db.query(Report).filter(
            Report.client_id == client.id,
            Report.status.in_([ReportStatusEnum.COMPLETED, ReportStatusEnum.SENT]),
        ).count()
        last_report = db.query(Report).filter(
            Report.client_id == client.id,
        ).order_by(Report.created_at.desc()).first()

        avg_cost = float(client_total) / client_reports if client_reports > 0 else 0.0
        # Project annual: avg_cost * reports_per_year based on frequency
        freq_multiplier = {"monthly": 12, "bimonthly": 6, "quarterly": 4}
        freq_val = client.frequency.value if hasattr(client.frequency, "value") else client.frequency
        annual_reports = freq_multiplier.get(freq_val, 12)
        projected = avg_cost * annual_reports + (settings.monthly_hosting_cost / max(total_clients, 1)) * 12

        client_costs.append(ClientCostSummary(
            client_id=client.id,
            company_name=client.company_name,
            total_cost_usd=float(client_total),
            total_reports=client_reports,
            avg_cost_per_report=avg_cost,
            projected_annual_cost=projected,
            last_report_date=last_report.created_at if last_report else None,
        ))

    projected_annual = monthly_avg * 12 + settings.monthly_hosting_cost * 12

    return DashboardStats(
        total_clients=total_clients,
        active_clients=active_clients,
        total_reports=total_reports,
        total_cost_usd=float(total_cost),
        monthly_avg_cost=monthly_avg,
        projected_annual_cost=projected_annual,
        reports_this_month=reports_this_month,
        client_costs=client_costs,
    )
