"""Client management API routes."""

from uuid import UUID
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database import get_db
from app.auth import get_current_user
from app.models.models import (
    Client, Recipient, Competitor, Report, CostLog,
    User, FrequencyEnum
)
from app.models.schemas import (
    ClientCreate, ClientUpdate, ClientResponse,
    ClientListResponse, RecipientCreate, RecipientResponse,
    CompetitorCreate, CompetitorResponse,
)

router = APIRouter(prefix="/api/clients", tags=["clients"])


def _compute_next_report_date(frequency: str, from_date: datetime = None) -> datetime:
    """Calculate next report date based on frequency."""
    from dateutil.relativedelta import relativedelta
    base = from_date or datetime.utcnow()
    delta_map = {
        "monthly": relativedelta(months=1),
        "bimonthly": relativedelta(months=2),
        "quarterly": relativedelta(months=3),
    }
    return base + delta_map.get(frequency, relativedelta(months=1))


# ── List all clients ───────────────────────────────────────────
@router.get("/", response_model=list[ClientListResponse])
def list_clients(
    active_only: bool = False,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    query = db.query(Client)
    if active_only:
        query = query.filter(Client.is_active == True)
    clients = query.order_by(Client.company_name).all()

    result = []
    for c in clients:
        total_cost = db.query(func.coalesce(func.sum(CostLog.cost_usd), 0.0)).filter(
            CostLog.client_id == c.id
        ).scalar()
        result.append(ClientListResponse(
            id=c.id,
            company_name=c.company_name,
            market_scope=c.market_scope,
            frequency=c.frequency.value if isinstance(c.frequency, FrequencyEnum) else c.frequency,
            is_active=c.is_active,
            next_report_date=c.next_report_date,
            recipient_count=len(c.recipients),
            report_count=len(c.reports),
            total_cost_usd=float(total_cost),
        ))
    return result


# ── Get single client ──────────────────────────────────────────
@router.get("/{client_id}", response_model=ClientResponse)
def get_client(
    client_id: UUID,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Cliente não encontrado")

    total_cost = db.query(func.coalesce(func.sum(CostLog.cost_usd), 0.0)).filter(
        CostLog.client_id == client.id
    ).scalar()

    resp = ClientResponse.model_validate(client)
    resp.total_reports = len(client.reports)
    resp.total_cost_usd = float(total_cost)
    return resp


# ── Create client ──────────────────────────────────────────────
@router.post("/", response_model=ClientResponse, status_code=201)
def create_client(
    data: ClientCreate,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    client = Client(
        company_name=data.company_name,
        market_scope=data.market_scope,
        market_keywords=data.market_keywords,
        frequency=data.frequency,
        notes=data.notes,
        next_report_date=_compute_next_report_date(data.frequency),
    )
    db.add(client)
    db.flush()

    for r in data.recipients:
        db.add(Recipient(client_id=client.id, email=r.email, name=r.name, is_active=r.is_active))
    for c in data.competitors:
        db.add(Competitor(
            client_id=client.id, company_name=c.company_name,
            website=c.website, description=c.description, is_benchmark=c.is_benchmark,
        ))

    db.commit()
    db.refresh(client)
    return ClientResponse.model_validate(client)


# ── Update client ──────────────────────────────────────────────
@router.put("/{client_id}", response_model=ClientResponse)
def update_client(
    client_id: UUID,
    data: ClientUpdate,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Cliente não encontrado")

    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(client, key, value)

    if "frequency" in update_data:
        client.next_report_date = _compute_next_report_date(data.frequency)

    client.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(client)
    return ClientResponse.model_validate(client)


# ── Delete client ──────────────────────────────────────────────
@router.delete("/{client_id}", status_code=204)
def delete_client(
    client_id: UUID,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Cliente não encontrado")
    db.delete(client)
    db.commit()


# ── Recipient management ──────────────────────────────────────
@router.post("/{client_id}/recipients", response_model=RecipientResponse, status_code=201)
def add_recipient(
    client_id: UUID,
    data: RecipientCreate,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Cliente não encontrado")

    recipient = Recipient(client_id=client_id, email=data.email, name=data.name)
    db.add(recipient)
    db.commit()
    db.refresh(recipient)
    return RecipientResponse.model_validate(recipient)


@router.delete("/{client_id}/recipients/{recipient_id}", status_code=204)
def remove_recipient(
    client_id: UUID,
    recipient_id: UUID,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    recipient = db.query(Recipient).filter(
        Recipient.id == recipient_id, Recipient.client_id == client_id
    ).first()
    if not recipient:
        raise HTTPException(status_code=404, detail="Destinatário não encontrado")
    db.delete(recipient)
    db.commit()


# ── Competitor management ─────────────────────────────────────
@router.post("/{client_id}/competitors", response_model=CompetitorResponse, status_code=201)
def add_competitor(
    client_id: UUID,
    data: CompetitorCreate,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    client = db.query(Client).filter(Client.id == client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Cliente não encontrado")

    competitor = Competitor(
        client_id=client_id, company_name=data.company_name,
        website=data.website, description=data.description, is_benchmark=data.is_benchmark,
    )
    db.add(competitor)
    db.commit()
    db.refresh(competitor)
    return CompetitorResponse.model_validate(competitor)


@router.delete("/{client_id}/competitors/{competitor_id}", status_code=204)
def remove_competitor(
    client_id: UUID,
    competitor_id: UUID,
    db: Session = Depends(get_db),
    _user: User = Depends(get_current_user),
):
    competitor = db.query(Competitor).filter(
        Competitor.id == competitor_id, Competitor.client_id == client_id
    ).first()
    if not competitor:
        raise HTTPException(status_code=404, detail="Concorrente não encontrado")
    db.delete(competitor)
    db.commit()
