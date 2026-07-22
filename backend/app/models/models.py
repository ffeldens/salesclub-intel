"""SQLAlchemy models for Sales Club Market Intelligence."""

import uuid
from datetime import datetime
from sqlalchemy import (
    Column, String, Text, Integer, Float, Boolean, DateTime,
    ForeignKey, Enum as SAEnum, JSON
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.database import Base
import enum


class FrequencyEnum(str, enum.Enum):
    MONTHLY = "monthly"
    BIMONTHLY = "bimonthly"
    QUARTERLY = "quarterly"


class ReportStatusEnum(str, enum.Enum):
    PENDING = "pending"
    GENERATING = "generating"
    COMPLETED = "completed"
    FAILED = "failed"
    SENT = "sent"


class AIProviderEnum(str, enum.Enum):
    ANTHROPIC = "anthropic"
    OPENAI = "openai"


# ── Users (Admin) ──────────────────────────────────────────────
class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    is_superadmin = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)


# ── Clients (Elite) ───────────────────────────────────────────
class Client(Base):
    __tablename__ = "clients"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    company_name = Column(String(255), nullable=False)
    market_scope = Column(Text, nullable=False)  # Descrição do mercado
    market_keywords = Column(JSON, default=list)  # Keywords para pesquisa
    frequency = Column(SAEnum(FrequencyEnum), default=FrequencyEnum.MONTHLY)
    is_active = Column(Boolean, default=True)
    next_report_date = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    notes = Column(Text, nullable=True)

    # Relationships
    recipients = relationship("Recipient", back_populates="client", cascade="all, delete-orphan")
    competitors = relationship("Competitor", back_populates="client", cascade="all, delete-orphan")
    reports = relationship("Report", back_populates="client", cascade="all, delete-orphan")
    cost_logs = relationship("CostLog", back_populates="client", cascade="all, delete-orphan")


# ── Recipients ─────────────────────────────────────────────────
class Recipient(Base):
    __tablename__ = "recipients"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    client_id = Column(UUID(as_uuid=True), ForeignKey("clients.id"), nullable=False)
    email = Column(String(255), nullable=False)
    name = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)

    client = relationship("Client", back_populates="recipients")


# ── Competitors / Benchmark Companies ──────────────────────────
class Competitor(Base):
    __tablename__ = "competitors"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    client_id = Column(UUID(as_uuid=True), ForeignKey("clients.id"), nullable=False)
    company_name = Column(String(255), nullable=False)
    website = Column(String(500), nullable=True)
    description = Column(Text, nullable=True)
    is_benchmark = Column(Boolean, default=False)  # True = benchmark, False = competitor

    client = relationship("Client", back_populates="competitors")


# ── Reports ────────────────────────────────────────────────────
class Report(Base):
    __tablename__ = "reports"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    client_id = Column(UUID(as_uuid=True), ForeignKey("clients.id"), nullable=False)
    title = Column(String(500), nullable=False)
    market_evaluated = Column(Text, nullable=False)
    analysis_period_start = Column(DateTime, nullable=False)
    analysis_period_end = Column(DateTime, nullable=False)
    executive_summary = Column(Text, nullable=True)
    opportunities = Column(JSON, default=list)  # List of opportunities
    threats = Column(JSON, default=list)  # List of threats
    top_news = Column(JSON, default=list)  # List of news items
    report_type = Column(String(20), default="intelligence")  # "intelligence" or "sizing"
    status = Column(SAEnum(ReportStatusEnum), default=ReportStatusEnum.PENDING)
    pdf_path = Column(String(500), nullable=True)
    # Market Sizing specific fields (TAM/SAM/SOM)
    sizing_data = Column(JSON, nullable=True)  # Full TAM/SAM/SOM data
    ai_provider_used = Column(SAEnum(AIProviderEnum), nullable=True)
    generation_time_seconds = Column(Float, nullable=True)
    sent_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    raw_ai_response = Column(Text, nullable=True)  # Full AI response for debugging

    # Relationships
    client = relationship("Client", back_populates="reports")
    sections = relationship("ReportSection", back_populates="report", cascade="all, delete-orphan")


# ── Report Sections (Chapters) ─────────────────────────────────
class ReportSection(Base):
    __tablename__ = "report_sections"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    report_id = Column(UUID(as_uuid=True), ForeignKey("reports.id"), nullable=False)
    chapter = Column(String(50), nullable=False)  # economicos, concorrentes, tecnologia, etc.
    title = Column(String(255), nullable=False)
    event_description = Column(Text, nullable=False)  # O acontecimento
    insight = Column(Text, nullable=False)  # O insight para o mercado no Brasil
    order = Column(Integer, default=0)

    report = relationship("Report", back_populates="sections")


# ── Cost Tracking ──────────────────────────────────────────────
class CostLog(Base):
    __tablename__ = "cost_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    client_id = Column(UUID(as_uuid=True), ForeignKey("clients.id"), nullable=False)
    report_id = Column(UUID(as_uuid=True), ForeignKey("reports.id"), nullable=True)
    provider = Column(SAEnum(AIProviderEnum), nullable=False)
    input_tokens = Column(Integer, default=0)
    output_tokens = Column(Integer, default=0)
    cost_usd = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)

    client = relationship("Client", back_populates="cost_logs")
