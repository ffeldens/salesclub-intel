"""Market Sizing (TAM/SAM/SOM) report generator.

Combines real IBGE/macro data with AI synthesis to produce
TAM, SAM, SOM estimates with methodology and sources.
"""

import json
import logging
import time
from datetime import datetime, timedelta
from uuid import UUID
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.models.models import (
    Client, Report, CostLog,
    ReportStatusEnum, AIProviderEnum,
)
from app.services.ai_provider import generate_with_fallback
from app.services.ibge_service import fetch_all_macro_data
from app.services.pdf_sizing_generator import generate_sizing_pdf
from app.services.email_service import send_report_email
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


SIZING_SYSTEM_PROMPT = """Você é um analista sênior de inteligência de mercado da Sales Club,
especializado em dimensionamento de mercado (Market Sizing) usando a metodologia TAM/SAM/SOM.

Você combina dados macroeconômicos reais do Brasil (IBGE, Banco Central) com análise setorial
para produzir estimativas fundamentadas de tamanho de mercado.

Responda SEMPRE em JSON válido com a estrutura exata solicitada. Não inclua markdown ou texto fora do JSON."""


def _build_sizing_prompt(client: Client, macro_data: dict) -> str:
    """Build the detailed prompt for market sizing generation."""
    competitors_list = ", ".join(
        [f"{c.company_name} ({'benchmark' if c.is_benchmark else 'concorrente'})"
         for c in client.competitors]
    ) or "Não especificados"

    keywords = ", ".join(client.market_keywords) if client.market_keywords else client.market_scope

    # Format macro data for the prompt
    macro_summary = []
    pib = macro_data.get("pib", {})
    if pib.get("available") and pib.get("pib_trimestral"):
        latest = pib["pib_trimestral"][-1]
        macro_summary.append(f"PIB último trimestre: R$ {latest.get('value_brl_millions', 'N/D')} milhões ({latest.get('period', '')})")

    pop = macro_data.get("population", {})
    if pop.get("available"):
        macro_summary.append(f"População Brasil ({pop.get('year', '')}): {pop.get('population', 'N/D')}")

    inflation = macro_data.get("inflation", {})
    if inflation.get("available") and inflation.get("ipca_monthly"):
        last_12 = inflation["ipca_monthly"]
        try:
            total_ipca = sum(float(m.get("ipca_percent", 0)) for m in last_12)
            macro_summary.append(f"IPCA acumulado 12 meses: {total_ipca:.2f}%")
        except (ValueError, TypeError):
            pass

    rates = macro_data.get("rates", {})
    if rates.get("available"):
        if rates.get("selic"):
            macro_summary.append(f"Taxa Selic: {rates['selic']}% a.a.")
        if rates.get("cdi"):
            macro_summary.append(f"CDI: {rates['cdi']}% a.a.")

    macro_text = "\n".join(f"- {item}" for item in macro_summary) if macro_summary else "Dados macroeconômicos não disponíveis no momento."

    return f"""Gere uma análise completa de dimensionamento de mercado (Market Sizing) com TAM, SAM e SOM:

**EMPRESA:** {client.company_name}
**MERCADO:** {client.market_scope}
**PALAVRAS-CHAVE DO SETOR:** {keywords}
**CONCORRENTES/BENCHMARKS:** {competitors_list}

**DADOS MACROECONÔMICOS REAIS DO BRASIL (IBGE/BCB):**
{macro_text}

Retorne um JSON com esta estrutura EXATA:

{{
  "title": "Dimensionamento de Mercado — {client.market_scope}",
  "executive_summary": "Resumo executivo de 2-3 parágrafos sobre o tamanho e potencial do mercado...",
  "tam": {{
    "label": "TAM — Total Addressable Market",
    "description": "Descrição do mercado total endereçável (2-3 frases explicando o que contempla)",
    "value_brl_billions": 0.0,
    "value_usd_billions": 0.0,
    "methodology": "Metodologia usada para estimar o TAM: top-down a partir de [fonte/dado]...",
    "sources": ["IBGE - Pesquisa Anual de Comércio 2023", "Outra fonte"],
    "growth_rate_percent": 0.0,
    "key_assumptions": ["Premissa 1", "Premissa 2"]
  }},
  "sam": {{
    "label": "SAM — Serviceable Addressable Market",
    "description": "Descrição do mercado endereçável pelo serviço (2-3 frases)",
    "value_brl_billions": 0.0,
    "value_usd_billions": 0.0,
    "methodology": "Metodologia usada para estimar o SAM...",
    "sources": ["Fonte 1", "Fonte 2"],
    "growth_rate_percent": 0.0,
    "filters_applied": ["Filtro geográfico: Brasil", "Filtro de segmento: ..."]
  }},
  "som": {{
    "label": "SOM — Serviceable Obtainable Market",
    "description": "Descrição do mercado que a empresa pode realisticamente capturar (2-3 frases)",
    "value_brl_billions": 0.0,
    "value_usd_billions": 0.0,
    "methodology": "Metodologia usada para estimar o SOM...",
    "sources": ["Fonte 1"],
    "growth_rate_percent": 0.0,
    "capture_strategy": "Estratégia para capturar essa fatia de mercado..."
  }},
  "market_dynamics": {{
    "drivers": [
      "Fator de crescimento 1: descrição...",
      "Fator de crescimento 2: descrição..."
    ],
    "barriers": [
      "Barreira 1: descrição...",
      "Barreira 2: descrição..."
    ],
    "trends": [
      "Tendência 1: descrição e impacto...",
      "Tendência 2: descrição e impacto..."
    ]
  }},
  "competitive_landscape": {{
    "total_players_estimate": 0,
    "market_concentration": "Alta/Média/Baixa — descrição...",
    "top_players": [
      {{
        "name": "Empresa X",
        "estimated_share_percent": 0.0,
        "positioning": "Descrição do posicionamento..."
      }}
    ]
  }},
  "projections": {{
    "year_1": {{
      "tam_brl_billions": 0.0,
      "sam_brl_billions": 0.0,
      "som_brl_billions": 0.0
    }},
    "year_3": {{
      "tam_brl_billions": 0.0,
      "sam_brl_billions": 0.0,
      "som_brl_billions": 0.0
    }},
    "year_5": {{
      "tam_brl_billions": 0.0,
      "sam_brl_billions": 0.0,
      "som_brl_billions": 0.0
    }},
    "cagr_percent": 0.0
  }},
  "recommendations": [
    "Recomendação estratégica 1...",
    "Recomendação estratégica 2...",
    "Recomendação estratégica 3..."
  ]
}}

REGRAS IMPORTANTES:
- Use os dados macroeconômicos reais fornecidos como base para os cálculos
- Valores em BRL devem usar câmbio real (aproxime USD/BRL ~5.0 se não tiver dado exato)
- Cite fontes reais (IBGE, Euromonitor, Statista, ABIA, ABRAS, etc.) — indique quando é estimativa
- Inclua 3-4 drivers, 3-4 barreiras e 3-4 tendências
- Inclua 3-5 top players no landscape competitivo
- Inclua 3-4 recomendações estratégicas
- Mantenha a resposta compacta — no máximo 2 frases por item em listas
- Retorne APENAS o JSON válido, sem markdown, sem ```json, sem texto adicional"""


class SizingGeneratorService:
    """Orchestrates Market Sizing report generation."""

    def __init__(self, db: Session):
        self.db = db

    def create_pending_report(self, client: Client) -> Report:
        """Create a new sizing report record in PENDING status."""
        now = datetime.utcnow()

        report = Report(
            client_id=client.id,
            title=f"Market Sizing — {client.company_name}",
            market_evaluated=client.market_scope,
            analysis_period_start=now - timedelta(days=365),
            analysis_period_end=now,
            report_type="sizing",
            status=ReportStatusEnum.PENDING,
        )
        self.db.add(report)
        self.db.flush()
        return report

    def generate_and_deliver(self, report_id: UUID, send_email: bool = False):
        """Full pipeline: IBGE data → AI generation → parse → save → PDF → email."""
        db = SessionLocal()
        try:
            report = db.query(Report).filter(Report.id == report_id).first()
            if not report:
                logger.error(f"Sizing report {report_id} not found")
                return

            client = report.client
            report.status = ReportStatusEnum.GENERATING
            db.commit()

            start_time = time.time()

            # 1. Fetch real macroeconomic data
            logger.info(f"Fetching IBGE/macro data for sizing report {report_id}...")
            macro_data = fetch_all_macro_data()

            # 2. Generate with AI
            user_prompt = _build_sizing_prompt(client, macro_data)
            ai_response = generate_with_fallback(SIZING_SYSTEM_PROMPT, user_prompt)

            # 3. Parse AI response
            try:
                content = ai_response.content.strip()
                if content.startswith("```"):
                    content = content.split("\n", 1)[1]
                    content = content.rsplit("```", 1)[0]
                data = json.loads(content)
            except json.JSONDecodeError as e:
                logger.warning(f"Initial JSON parse failed for sizing: {e}")
                # Try repair
                from app.services.report_generator import _try_repair_json
                data = _try_repair_json(content)
                if data is None:
                    logger.error(f"Failed to parse sizing AI response")
                    report.status = ReportStatusEnum.FAILED
                    report.raw_ai_response = ai_response.content
                    db.commit()
                    return
                logger.info("Successfully repaired truncated sizing JSON")

            # 4. Save report data
            report.title = data.get("title", report.title)
            report.executive_summary = data.get("executive_summary", "")
            report.sizing_data = data  # Store full TAM/SAM/SOM data
            report.ai_provider_used = AIProviderEnum(ai_response.provider)
            report.generation_time_seconds = time.time() - start_time
            report.raw_ai_response = ai_response.content

            # Store macro data used for transparency
            if "macro_data_used" not in (data or {}):
                report.sizing_data["macro_data_used"] = macro_data

            # 5. Log cost
            cost_log = CostLog(
                client_id=client.id,
                report_id=report.id,
                provider=AIProviderEnum(ai_response.provider),
                input_tokens=ai_response.input_tokens,
                output_tokens=ai_response.output_tokens,
                cost_usd=ai_response.cost_usd,
            )
            db.add(cost_log)

            # 6. Generate PDF
            try:
                pdf_path = generate_sizing_pdf(report, client, data, db)
                report.pdf_path = pdf_path
            except Exception as e:
                logger.error(f"Sizing PDF generation failed: {e}", exc_info=True)

            report.status = ReportStatusEnum.COMPLETED
            db.commit()

            logger.info(
                f"Sizing report {report_id} generated in {report.generation_time_seconds:.1f}s "
                f"via {ai_response.provider} (cost: ${ai_response.cost_usd:.4f})"
            )

            # 7. Send email if requested
            if send_email:
                self._send_email(report.id, db)

        except Exception as e:
            logger.error(f"Sizing report generation failed for {report_id}: {e}", exc_info=True)
            try:
                report = db.query(Report).filter(Report.id == report_id).first()
                if report:
                    report.status = ReportStatusEnum.FAILED
                    db.commit()
            except Exception:
                pass
        finally:
            db.close()

    def _send_email(self, report_id: UUID, db: Session):
        """Send sizing report PDF to all active recipients."""
        report = db.query(Report).filter(Report.id == report_id).first()
        if not report or not report.pdf_path:
            return

        recipients = [r for r in report.client.recipients if r.is_active]
        if not recipients:
            logger.warning(f"No active recipients for client {report.client.company_name}")
            return

        try:
            send_report_email(report, recipients)
            report.status = ReportStatusEnum.SENT
            report.sent_at = datetime.utcnow()
            db.commit()
            logger.info(f"Sizing report {report_id} sent to {len(recipients)} recipients")
        except Exception as e:
            logger.error(f"Sizing email sending failed: {e}")

    def send_report_email(self, report_id: UUID):
        """Public method for re-sending emails."""
        db = SessionLocal()
        try:
            self._send_email(report_id, db)
        finally:
            db.close()
