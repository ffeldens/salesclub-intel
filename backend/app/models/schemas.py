"""Pydantic schemas for API request/response validation."""

from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime
from uuid import UUID


# ── Auth ───────────────────────────────────────────────────────
class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class LoginRequest(BaseModel):
    email: str
    password: str


# ── User Management ───────────────────────────────────────────
class UserCreate(BaseModel):
    email: str
    password: str
    full_name: str


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    email: Optional[str] = None
    password: Optional[str] = None
    is_active: Optional[bool] = None


class UserResponse(BaseModel):
    id: UUID
    email: str
    full_name: str
    is_active: bool
    is_superadmin: bool
    created_at: datetime

    class Config:
        from_attributes = True


# ── Recipient Schemas ──────────────────────────────────────────
class RecipientCreate(BaseModel):
    email: str
    name: str
    is_active: bool = True


class RecipientResponse(BaseModel):
    id: UUID
    email: str
    name: str
    is_active: bool

    class Config:
        from_attributes = True


# ── Competitor Schemas ─────────────────────────────────────────
class CompetitorCreate(BaseModel):
    company_name: str
    website: Optional[str] = None
    description: Optional[str] = None
    is_benchmark: bool = False


class CompetitorResponse(BaseModel):
    id: UUID
    company_name: str
    website: Optional[str]
    description: Optional[str]
    is_benchmark: bool

    class Config:
        from_attributes = True


# ── Client Schemas ─────────────────────────────────────────────
class ClientCreate(BaseModel):
    company_name: str
    market_scope: str
    market_keywords: list[str] = []
    frequency: str = "monthly"
    notes: Optional[str] = None
    recipients: list[RecipientCreate] = []
    competitors: list[CompetitorCreate] = []


class ClientUpdate(BaseModel):
    company_name: Optional[str] = None
    market_scope: Optional[str] = None
    market_keywords: Optional[list[str]] = None
    frequency: Optional[str] = None
    is_active: Optional[bool] = None
    notes: Optional[str] = None


class ClientResponse(BaseModel):
    id: UUID
    company_name: str
    market_scope: str
    market_keywords: list[str]
    frequency: str
    is_active: bool
    next_report_date: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    notes: Optional[str]
    recipients: list[RecipientResponse] = []
    competitors: list[CompetitorResponse] = []
    total_reports: int = 0
    total_cost_usd: float = 0.0

    class Config:
        from_attributes = True


class ClientListResponse(BaseModel):
    id: UUID
    company_name: str
    market_scope: str
    frequency: str
    is_active: bool
    next_report_date: Optional[datetime]
    recipient_count: int = 0
    report_count: int = 0
    total_cost_usd: float = 0.0

    class Config:
        from_attributes = True


# ── Report Schemas ─────────────────────────────────────────────
class ReportSectionResponse(BaseModel):
    id: UUID
    chapter: str
    title: str
    event_description: str
    insight: str
    order: int

    class Config:
        from_attributes = True


class ReportResponse(BaseModel):
    id: UUID
    client_id: UUID
    title: str
    report_type: str = "intelligence"
    market_evaluated: str
    analysis_period_start: datetime
    analysis_period_end: datetime
    executive_summary: Optional[str]
    opportunities: list
    threats: list
    top_news: list
    status: str
    pdf_path: Optional[str]
    ai_provider_used: Optional[str]
    generation_time_seconds: Optional[float]
    sent_at: Optional[datetime]
    created_at: datetime
    sections: list[ReportSectionResponse] = []
    sizing_data: Optional[dict] = None

    class Config:
        from_attributes = True


class ReportListResponse(BaseModel):
    id: UUID
    client_id: UUID
    title: str
    report_type: str = "intelligence"
    status: str
    analysis_period_start: datetime
    analysis_period_end: datetime
    ai_provider_used: Optional[str]
    sent_at: Optional[datetime]
    created_at: datetime
    company_name: str = ""

    class Config:
        from_attributes = True


class GenerateReportRequest(BaseModel):
    client_id: UUID
    send_immediately: bool = False


class GenerateSizingRequest(BaseModel):
    client_id: UUID
    send_immediately: bool = False


class GenerateTrendsRequest(BaseModel):
    client_id: UUID
    send_immediately: bool = False


# ── Cost / Analytics Schemas ───────────────────────────────────
class CostLogResponse(BaseModel):
    id: UUID
    client_id: UUID
    report_id: Optional[UUID]
    provider: str
    input_tokens: int
    output_tokens: int
    cost_usd: float
    created_at: datetime

    class Config:
        from_attributes = True


class ClientCostSummary(BaseModel):
    client_id: UUID
    company_name: str
    total_cost_usd: float
    total_reports: int
    avg_cost_per_report: float
    projected_annual_cost: float
    last_report_date: Optional[datetime]


class DashboardStats(BaseModel):
    total_clients: int
    active_clients: int
    total_reports: int
    total_cost_usd: float
    monthly_avg_cost: float
    projected_annual_cost: float
    reports_this_month: int
    client_costs: list[ClientCostSummary]
