"""Digital Trends report generator.

Combines Google Trends (free) + SerpApi (paid) + GEO (AI visibility) + AI synthesis
to produce competitive digital intelligence reports.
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
from app.services.google_trends_service import fetch_all_trends_data
from app.services.serpapi_service import fetch_all_serp_data
from app.services.geo_service import fetch_geo_data
from app.services.pdf_trends_generator import generate_trends_pdf
from app.services.email_service import send_report_email
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


TRENDS_SYSTEM_PROMPT = """Você é um analista sênior de inteligência digital da Sales Club,
especializado em análise de tendências digitais, SEO competitivo e presença online.

Você combina dados reais do Google Trends e rankings de busca (SERP) com análise estratégica
para produzir relatórios acionáveis sobre o posicionamento digital de empresas e seus concorrentes.

Responda SEMPRE em JSON válido com a estrutura exata solicitada. Não inclua markdown ou texto fora do JSON."""


def _build_trends_prompt(
    client: Client,
    trends_data: dict,
    serp_data: dict,
    geo_data: dict = None,
) -> str:
    """Build the detailed prompt for digital trends analysis."""
    competitors_list = ", ".join(
        [f"{c.company_name} ({c.website or 'sem site'})"
         for c in client.competitors]
    ) or "Não especificados"

    keywords = ", ".join(client.market_keywords) if client.market_keywords else client.market_scope

    # Summarize Google Trends data
    trends_summary = []
    iot = trends_data.get("interest_over_time", {})
    if iot.get("available"):
        for kw, trend_info in iot.get("trends", {}).items():
            direction = "crescendo" if trend_info["direction"] == "up" else (
                "caindo" if trend_info["direction"] == "down" else "estável"
            )
            trends_summary.append(
                f"- '{kw}': {direction} ({trend_info['change_percent']:+.1f}%), "
                f"interesse médio atual: {trend_info['avg_interest_current']}/100"
            )

    related = trends_data.get("related_queries", {})
    rising_queries = []
    if related.get("available"):
        for kw, queries in related.get("queries", {}).items():
            for rq in queries.get("rising", [])[:3]:
                rising_queries.append(f"- '{rq['query']}' (crescimento: {rq['value']})")

    trends_text = "\n".join(trends_summary) if trends_summary else "Dados do Google Trends não disponíveis."
    rising_text = "\n".join(rising_queries[:10]) if rising_queries else "Sem queries em alta detectadas."

    # Summarize SERP/competitor data
    serp_sections = []

    if serp_data.get("available"):
        # 1. Organic results for each keyword (who ranks on Google right now)
        top_serp = serp_data.get("top_keyword_serp", {})
        if top_serp.get("available"):
            kw = top_serp.get("keyword", "")
            organic = top_serp.get("organic_results", [])[:10]
            if organic:
                serp_sections.append(f"Resultados orgânicos reais do Google para '{kw}':")
                for r in organic:
                    serp_sections.append(
                        f"  #{r['position']}: {r['domain']} — \"{r['title']}\""
                    )
            ads = top_serp.get("ads", [])
            if ads:
                serp_sections.append(f"Anúncios pagos encontrados para '{kw}':")
                for ad in ads:
                    serp_sections.append(f"  - {ad.get('domain', '')} — \"{ad.get('title', '')}\"")
            features = top_serp.get("serp_features", [])
            if features:
                serp_sections.append(f"SERP features presentes: {', '.join(features)}")
            total_results = top_serp.get("total_results")
            if total_results:
                serp_sections.append(f"Total de resultados indexados: {total_results}")

        # 2. Keyword-by-keyword results from competitor tracking
        comp_tracking = serp_data.get("competitor_tracking", {})
        if comp_tracking.get("available"):
            kw_results = comp_tracking.get("keyword_results", {})
            for kw, kw_data in kw_results.items():
                if kw == top_serp.get("keyword", ""):
                    continue  # Already shown above
                positions = kw_data.get("positions", {})
                features = kw_data.get("serp_features", [])
                if positions:
                    visible = [f"{d} (pos. {p['organic_position']})"
                               for d, p in positions.items() if p.get("organic_position")]
                    if visible:
                        serp_sections.append(f"Para '{kw}': concorrentes encontrados — {', '.join(visible)}")
                    else:
                        serp_sections.append(f"Para '{kw}': nenhum concorrente direto nos top 20 do Google")

            # 3. Competitor summary
            comp_summary = comp_tracking.get("competitor_summary", {})
            if comp_summary:
                serp_sections.append("\nResumo de presença orgânica dos concorrentes:")
                for domain, summary in comp_summary.items():
                    avg_pos = summary.get("avg_position", "N/A")
                    best_pos = summary.get("best_position", "N/A")
                    ranking_count = summary.get("keywords_ranking", 0)
                    total = summary.get("total_keywords_checked", 0)
                    serp_sections.append(
                        f"- {domain}: posição média {avg_pos}, melhor posição {best_pos}, "
                        f"aparece em {ranking_count}/{total} keywords"
                    )
        else:
            # No competitor domains — use additional keyword SERPs
            additional = comp_tracking.get("additional_keyword_serps", {})
            for kw, kw_data in additional.items():
                top5 = kw_data.get("organic_top5", [])
                if top5:
                    serp_sections.append(f"\nResultados orgânicos reais do Google para '{kw}':")
                    for r in top5:
                        serp_sections.append(
                            f"  #{r['position']}: {r['domain']} — \"{r['title']}\""
                        )
                    if kw_data.get("has_ads"):
                        serp_sections.append(f"  (anúncios pagos presentes)")
                    features = kw_data.get("serp_features", [])
                    if features:
                        serp_sections.append(f"  SERP features: {', '.join(features)}")

    serp_text = "\n".join(serp_sections) if serp_sections else "Dados de SERP não disponíveis (SerpApi não configurada)."

    # GEO data
    geo_text = "Dados de GEO não disponíveis."
    if geo_data and geo_data.get("available", False):
        geo_text = geo_data.get("summary", geo_text)

    return f"""Gere uma análise completa de tendências digitais e SEO competitivo:

**EMPRESA:** {client.company_name}
**MERCADO:** {client.market_scope}
**PALAVRAS-CHAVE MONITORADAS:** {keywords}
**CONCORRENTES/BENCHMARKS:** {competitors_list}

**DADOS REAIS DO GOOGLE TRENDS (Brasil, últimos 3 meses):**
{trends_text}

**QUERIES EM ALTA RELACIONADAS:**
{rising_text}

**DADOS REAIS DE SERP (posições orgânicas Google):**
{serp_text}

**PRESENÇA EM IA GENERATIVA (GEO — Generative Engine Optimization):**
{geo_text}

Retorne um JSON com esta estrutura EXATA:

{{
  "title": "Tendências Digitais — {client.market_scope}",
  "executive_summary": "Resumo executivo de 2-3 parágrafos sobre o cenário digital do mercado e posicionamento dos players...",
  "search_landscape": {{
    "overview": "Visão geral de 2-3 frases sobre o cenário de busca deste mercado no Brasil",
    "total_search_volume_trend": "Crescendo/Estável/Caindo — contexto...",
    "dominant_players": [
      {{
        "domain": "empresa.com.br",
        "strength": "Alta/Média/Baixa",
        "analysis": "Análise do posicionamento digital — 2 frases max"
      }}
    ],
    "keyword_opportunities": [
      {{
        "keyword": "keyword com oportunidade",
        "current_difficulty": "Alta/Média/Baixa",
        "opportunity_type": "Tipo: content gap / low competition / rising trend",
        "recommendation": "Ação recomendada — 1-2 frases"
      }}
    ]
  }},
  "trend_analysis": {{
    "rising_topics": [
      {{
        "topic": "Tema em ascensão",
        "growth_signal": "Descrição do sinal de crescimento",
        "relevance": "Por que isso importa para {client.company_name}",
        "action": "O que fazer com essa tendência"
      }}
    ],
    "declining_topics": [
      {{
        "topic": "Tema em declínio",
        "signal": "Descrição do sinal",
        "implication": "Implicação estratégica"
      }}
    ],
    "seasonal_patterns": [
      "Padrão sazonal 1 identificado...",
      "Padrão sazonal 2..."
    ]
  }},
  "competitive_digital_analysis": [
    {{
      "competitor": "Nome do concorrente",
      "domain": "dominio.com.br",
      "digital_strength": "1-10",
      "seo_position": "Forte/Médio/Fraco com contexto",
      "content_strategy": "Análise da estratégia de conteúdo — 2 frases",
      "paid_presence": "Análise da presença paga — 1-2 frases",
      "key_differentiator": "Principal diferencial digital"
    }}
  ],
  "content_opportunities": [
    {{
      "title": "Oportunidade de conteúdo",
      "type": "blog / landing page / video / tool / guide",
      "target_keywords": ["keyword 1", "keyword 2"],
      "estimated_impact": "Alto/Médio/Baixo",
      "description": "Descrição da oportunidade — 2-3 frases"
    }}
  ],
  "digital_threats": [
    {{
      "threat": "Ameaça digital identificada",
      "severity": "Alta/Média/Baixa",
      "description": "Descrição da ameaça — 2 frases",
      "mitigation": "Como mitigar — 1-2 frases"
    }}
  ],
  "geo_analysis": {{
    "client_visibility_score": 0,
    "overview": "Análise de 2-3 frases sobre a presença da empresa em respostas de IA generativa (ChatGPT, Claude, Perplexity, Gemini)",
    "findings": [
      {{
        "entity": "Nome da empresa/concorrente analisado",
        "visibility": "alta/média/baixa/ausente",
        "implication": "Implicação estratégica — 1-2 frases"
      }}
    ],
    "optimization_actions": [
      {{
        "action": "Descrição da ação para melhorar presença em IA",
        "priority": "Alta/Média/Baixa",
        "expected_impact": "Resultado esperado — 1 frase"
      }}
    ]
  }},
  "recommendations": [
    {{
      "priority": 1,
      "area": "SEO / Content / Paid / Social / Tech / GEO",
      "title": "Título da recomendação",
      "description": "Descrição detalhada — 2-3 frases",
      "expected_impact": "Impacto esperado — 1 frase",
      "effort": "Alto/Médio/Baixo"
    }}
  ]
}}

REGRAS IMPORTANTES:
- Use os dados reais fornecidos como base para a análise — não invente dados
- Se dados de SERP não estiverem disponíveis, foque nos dados de Google Trends
- Use os dados de GEO (presença em IA generativa) para a seção geo_analysis — o client_visibility_score deve refletir os dados reais fornecidos
- Inclua 3-5 dominant players no search landscape
- Inclua 4-6 keyword opportunities
- Inclua 4-5 rising topics e 2-3 declining topics
- Inclua análise digital para cada concorrente listado
- Inclua 4-6 content opportunities
- Inclua 3-4 digital threats
- Inclua 3-5 findings no geo_analysis, cada um com entity (nome da empresa), visibility (alta/média/baixa/ausente) e implication
- Inclua 3-4 optimization_actions no geo_analysis, cada um com action, priority (Alta/Média/Baixa) e expected_impact
- Inclua 5-7 recomendações prioritizadas (priority 1 = mais urgente), incluindo pelo menos 1 de área "GEO"
- Mantenha a resposta compacta — max 1-2 frases por item descritivo
- TODAS as 8 seções devem estar presentes no JSON — não omita nenhuma seção
- Priorize completude sobre profundidade: melhor todas as seções com textos curtos do que poucas seções com textos longos
- Retorne APENAS o JSON válido, sem markdown, sem ```json"""


class TrendsGeneratorService:
    """Orchestrates Digital Trends report generation."""

    def __init__(self, db: Session):
        self.db = db

    def create_pending_report(self, client: Client) -> Report:
        """Create a new trends report record in PENDING status."""
        now = datetime.utcnow()

        report = Report(
            client_id=client.id,
            title=f"Tendências Digitais — {client.company_name}",
            market_evaluated=client.market_scope,
            analysis_period_start=now - timedelta(days=90),
            analysis_period_end=now,
            report_type="trends",
            status=ReportStatusEnum.PENDING,
        )
        self.db.add(report)
        self.db.flush()
        return report

    def generate_and_deliver(self, report_id: UUID, send_email: bool = False):
        """Full pipeline: Google Trends + SerpApi → AI → parse → save → PDF → email."""
        db = SessionLocal()
        try:
            report = db.query(Report).filter(Report.id == report_id).first()
            if not report:
                logger.error(f"Trends report {report_id} not found")
                return

            client = report.client
            report.status = ReportStatusEnum.GENERATING
            db.commit()

            start_time = time.time()

            # 1. Fetch Google Trends data (free)
            keywords = client.market_keywords or [client.market_scope]
            logger.info(f"Fetching Google Trends for {keywords}...")
            trends_data = fetch_all_trends_data(keywords)

            # 2. Fetch SerpApi data (paid, optional)
            competitor_domains = [
                c.website for c in client.competitors
                if c.website
            ]
            logger.info(f"Fetching SERP data for {len(competitor_domains)} competitors...")
            serp_data = fetch_all_serp_data(
                keywords=keywords,
                competitor_domains=competitor_domains,
                api_key=settings.serpapi_api_key,
            )

            # 3. Fetch GEO data (AI visibility — uses existing API keys)
            competitor_names = [c.company_name for c in client.competitors]
            logger.info(f"Running GEO analysis for {client.company_name}...")
            try:
                geo_result = fetch_geo_data(
                    company_name=client.company_name,
                    market_scope=client.market_scope,
                    competitor_names=competitor_names,
                )
                geo_data = {
                    "available": geo_result.available,
                    "summary": geo_result.summary,
                    "client_visibility_score": geo_result.client_visibility_score,
                    "client_mentions": geo_result.client_mentions,
                    "total_checks": geo_result.total_checks,
                    "competitor_mentions": geo_result.competitor_mentions,
                    "questions_asked": [
                        {"question": q["question"]} for q in geo_result.questions_asked
                    ],
                }
            except Exception as e:
                logger.warning(f"GEO analysis failed (non-fatal): {e}")
                geo_data = {"available": False, "error": str(e)}

            # 4. Generate with AI
            user_prompt = _build_trends_prompt(client, trends_data, serp_data, geo_data)
            ai_response = generate_with_fallback(TRENDS_SYSTEM_PROMPT, user_prompt)

            # 5. Parse AI response
            try:
                content = ai_response.content.strip()
                if content.startswith("```"):
                    content = content.split("\n", 1)[1]
                    content = content.rsplit("```", 1)[0]
                data = json.loads(content)
            except json.JSONDecodeError as e:
                logger.warning(f"Initial JSON parse failed for trends: {e}")
                from app.services.report_generator import _try_repair_json
                data = _try_repair_json(content)
                if data is None:
                    logger.error("Failed to parse trends AI response")
                    report.status = ReportStatusEnum.FAILED
                    report.raw_ai_response = ai_response.content
                    db.commit()
                    return
                logger.info("Successfully repaired truncated trends JSON")

            # 4b. Validate completeness — warn on missing sections
            expected_sections = [
                "executive_summary", "search_landscape", "trend_analysis",
                "competitive_digital_analysis", "content_opportunities",
                "digital_threats", "geo_analysis", "recommendations",
            ]
            missing = [s for s in expected_sections if not data.get(s)]
            if missing:
                logger.warning(
                    f"Trends report for {client.company_name} missing sections: {missing}. "
                    f"AI stop_reason={getattr(ai_response, 'stop_reason', 'unknown')}, "
                    f"output_tokens={ai_response.output_tokens}"
                )

            # 5. Save report data
            report.title = data.get("title", report.title)
            report.executive_summary = data.get("executive_summary", "")
            report.sizing_data = {
                **data,
                "raw_trends_data": trends_data,
                "raw_serp_data": {
                    k: v for k, v in serp_data.items()
                    if k != "competitor_tracking"  # Don't store full SERP results (too large)
                } if serp_data.get("available") else {"available": False},
                "raw_geo_data": geo_data,
            }
            report.ai_provider_used = AIProviderEnum(ai_response.provider)
            report.generation_time_seconds = time.time() - start_time
            report.raw_ai_response = ai_response.content

            # 6. Log cost
            cost_log = CostLog(
                client_id=client.id,
                report_id=report.id,
                provider=AIProviderEnum(ai_response.provider),
                input_tokens=ai_response.input_tokens,
                output_tokens=ai_response.output_tokens,
                cost_usd=ai_response.cost_usd,
            )
            db.add(cost_log)

            # 7. Generate PDF
            try:
                pdf_path = generate_trends_pdf(report, client, data, db)
                report.pdf_path = pdf_path
            except Exception as e:
                logger.error(f"Trends PDF generation failed: {e}", exc_info=True)

            report.status = ReportStatusEnum.COMPLETED
            db.commit()

            logger.info(
                f"Trends report {report_id} generated in {report.generation_time_seconds:.1f}s "
                f"via {ai_response.provider} (cost: ${ai_response.cost_usd:.4f})"
            )

            # 8. Send email if requested
            if send_email:
                self._send_email(report.id, db)

        except Exception as e:
            logger.error(f"Trends report generation failed for {report_id}: {e}", exc_info=True)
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
        report = db.query(Report).filter(Report.id == report_id).first()
        if not report or not report.pdf_path:
            return
        recipients = [r for r in report.client.recipients if r.is_active]
        if not recipients:
            return
        try:
            send_report_email(report, recipients)
            report.status = ReportStatusEnum.SENT
            report.sent_at = datetime.utcnow()
            db.commit()
        except Exception as e:
            logger.error(f"Trends email sending failed: {e}")

    def send_report_email(self, report_id: UUID):
        db = SessionLocal()
        try:
            self._send_email(report_id, db)
        finally:
            db.close()
