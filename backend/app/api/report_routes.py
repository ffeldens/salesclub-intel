"""Report management and generation API routes."""

from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse
from jose import JWTError, jwt
from sqlalchemy.orm import Session
from app.database import get_db
from app.auth import get_current_user
from app.config import get_settings
from app.models.models import Client, Report, User, ReportStatusEnum
from app.models.schemas import (
    ReportResponse, ReportListResponse,
    GenerateReportRequest, GenerateSizingRequest, GenerateTrendsRequest,
)
from app.services.report_generator import ReportGeneratorService
from app.services.sizing_generator import SizingGeneratorService
from app.services.trends_generator import TrendsGeneratorService

router = APIRouter(prefix="/api/reports", tags=["reports"])


# ── List all reports (optionally filter by client) ─────────────
@router.get("/", response_model=list[ReportListResponse])
def list_reports(
    client_id: UUID = None,
    limit: int = 50,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    query = db.query(Report).join(Client)
    if client_id:
        query = query.filter(Report.client_id == client_id)
    reports = query.order_by(Report.created_at.desc()).limit(limit).all()

    return [
        ReportListResponse(
            id=r.id,
            client_id=r.client_id,
            title=r.title,
            report_type=r.report_type or "intelligence",
            status=r.status.value if isinstance(r.status, ReportStatusEnum) else r.status,
            analysis_period_start=r.analysis_period_start,
            analysis_period_end=r.analysis_period_end,
            ai_provider_used=r.ai_provider_used.value if r.ai_provider_used else None,
            sent_at=r.sent_at,
            created_at=r.created_at,
            company_name=r.client.company_name,
        )
        for r in reports
    ]


# ── Get single report ─────────────────────────────────────────
@router.get("/{report_id}", response_model=ReportResponse)
def get_report(
    report_id: UUID,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Relatório não encontrado")
    return ReportResponse.model_validate(report)


# ── Download report PDF ───────────────────────────────────────
@router.get("/{report_id}/pdf")
def download_report_pdf(
    report_id: UUID,
    token: str = None,
    db: Session = Depends(get_db),
):
    # Authenticate via query parameter token (needed for browser tab downloads)
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    settings = get_settings()
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
        email: str = payload.get("sub")
        if email is None:
            raise HTTPException(status_code=401, detail="Token inválido")
    except JWTError:
        raise HTTPException(status_code=401, detail="Token inválido ou expirado")
    user = db.query(User).filter(User.email == email, User.is_active == True).first()
    if user is None:
        raise HTTPException(status_code=401, detail="Usuário não encontrado")

    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Relatório não encontrado")
    if not report.pdf_path:
        raise HTTPException(status_code=404, detail="PDF ainda não gerado")

    # Dynamic filename based on report type
    prefix = "sizing" if report.report_type == "sizing" else "relatorio"
    return FileResponse(
        path=report.pdf_path,
        media_type="application/pdf",
        filename=f"{prefix}_{report.client.company_name}_{report.analysis_period_end.strftime('%Y-%m')}.pdf",
    )


# ── Generate report (background task) ─────────────────────────
@router.post("/generate", status_code=202)
def generate_report(
    request: GenerateReportRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    client = db.query(Client).filter(Client.id == request.client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Cliente não encontrado")

    # Create pending report record
    service = ReportGeneratorService(db)
    report = service.create_pending_report(client)
    db.commit()

    # Generate in background
    background_tasks.add_task(
        service.generate_and_deliver,
        report_id=report.id,
        send_email=request.send_immediately,
    )

    return {
        "message": "Geração do relatório iniciada",
        "report_id": str(report.id),
        "status": "generating",
    }


# ── Re-send report email ─────────────────────────────────────
@router.post("/{report_id}/send", status_code=202)
def send_report(
    report_id: UUID,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    report = db.query(Report).filter(Report.id == report_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Relatório não encontrado")
    if report.status != ReportStatusEnum.COMPLETED and report.status != ReportStatusEnum.SENT:
        raise HTTPException(status_code=400, detail="Relatório ainda não está pronto")

    service = ReportGeneratorService(db)
    background_tasks.add_task(service.send_report_email, report_id=report.id)

    return {"message": "Envio do relatório iniciado"}


# ── Generate Market Sizing report (background task) ──────────
@router.post("/generate-sizing", status_code=202)
def generate_sizing_report(
    request: GenerateSizingRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    client = db.query(Client).filter(Client.id == request.client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Cliente não encontrado")

    service = SizingGeneratorService(db)
    report = service.create_pending_report(client)
    db.commit()

    background_tasks.add_task(
        service.generate_and_deliver,
        report_id=report.id,
        send_email=request.send_immediately,
    )

    return {
        "message": "Geração do Market Sizing iniciada",
        "report_id": str(report.id),
        "status": "generating",
    }


# ── Generate Digital Trends report (background task) ─────────
@router.post("/generate-trends", status_code=202)
def generate_trends_report(
    request: GenerateTrendsRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    client = db.query(Client).filter(Client.id == request.client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Cliente não encontrado")

    service = TrendsGeneratorService(db)
    report = service.create_pending_report(client)
    db.commit()

    background_tasks.add_task(
        service.generate_and_deliver,
        report_id=report.id,
        send_email=request.send_immediately,
    )

    return {
        "message": "Geração do relatório de Tendências Digitais iniciada",
        "report_id": str(report.id),
        "status": "generating",
    }
