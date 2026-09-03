"""Report generation orchestrator — coordinates AI, PDF, and email services."""

import json
import logging
import time
from datetime import datetime, timedelta
from uuid import UUID
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.models.models import (
    Client, Report, ReportSection, CostLog,
    ReportStatusEnum, AIProviderEnum,
)
from app.services.ai_provider import generate_with_fallback
from app.services.pdf_generator import generate_report_pdf
from app.services.email_service import send_report_email
from app.services.serpapi_service import fetch_market_news
from app.services.google_news_service import fetch_market_news_rss
from app.services.ibge_service import fetch_all_macro_data
from app.services.google_trends_service import fetch_all_trends_data
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


def _try_repair_json(content: str) -> dict | None:
    """
    Attempt to repair truncated JSON by closing open brackets/braces.
    Returns parsed dict on success, None on failure.
    """
    # Strategy 1: Try progressively closing open structures
    for suffix in [']}]}', '"]}]}', '"}]}]}', '"]}]}]}', '"}]}]}]}']:
        try:
            return json.loads(content + suffix)
        except json.JSONDecodeError:
            continue

    # Strategy 2: Find the last valid comma and close everything
    # Count open braces/brackets
    open_braces = 0
    open_brackets = 0
    in_string = False
    escape_next = False
    last_valid_pos = 0

    for i, ch in enumerate(content):
        if escape_next:
            escape_next = False
            continue
        if ch == '\\' and in_string:
            escape_next = True
            continue
        if ch == '"' and not escape_next:
            in_string = not in_string
            continue
        if in_string:
            continue
        if ch == '{':
            open_braces += 1
        elif ch == '}':
            open_braces -= 1
            last_valid_pos = i
        elif ch == '[':
            open_brackets += 1
        elif ch == ']':
            open_brackets -= 1
            last_valid_pos = i

    # Try truncating at last valid closing point and adding missing closers
    if last_valid_pos > 0:
        truncated = content[:last_valid_pos + 1]
        # Recount what's still open
        open_b = 0
        open_k = 0
        in_str = False
        esc = False
        for ch in truncated:
            if esc:
                esc = False
                continue
            if ch == '\\' and in_str:
                esc = True
                continue
            if ch == '"' and not esc:
                in_str = not in_str
                continue
            if in_str:
                continue
            if ch == '{':
                open_b += 1
            elif ch == '}':
                open_b -= 1
            elif ch == '[':
                open_k += 1
            elif ch == ']':
                open_k -= 1
        closing = ']' * open_k + '}' * open_b
        try:
            return json.loads(truncated + closing)
        except json.JSONDecodeError:
            pass

    return None


def _build_data_context(client: Client, news: dict, macro: dict, trends: dict) -> str:
    """Formata os DADOS REAIS coletados (notícias, IBGE, Trends) para o prompt."""
    parts: list[str] = []

    # 1. Notícias reais (Google News via SerpApi)
    articles = (news or {}).get("articles", [])
    if articles:
        parts.append("### NOTÍCIAS REAIS COLETADAS (Google News — use SOMENTE estas em top_news e nos movimentos de concorrentes)")
        for i, a in enumerate(articles, 1):
            q = (a.get("query") or "").strip()
            qtag = f' [busca: "{q}"]' if q else ""
            parts.append(
                f'[{i}] "{a.get("title", "")}" — {a.get("source", "")} '
                f'({a.get("date", "s/ data")}){qtag} — {a.get("link", "")}'
            )
            snip = (a.get("snippet") or "").strip()
            if snip:
                parts.append(f"    {snip}")
    else:
        parts.append(
            "### NOTÍCIAS REAIS: nenhuma disponível nesta coleta (SerpApi sem chave ou sem resultados). "
            "NÃO invente notícias — inclua no top_news apenas fatos de conhecimento público amplo e recente, "
            "sem fabricar fonte/URL/data."
        )

    # 2. Indicadores econômicos reais (IBGE / BrasilAPI)
    macro_avail = {
        k: v for k, v in (macro or {}).items()
        if isinstance(v, dict) and v.get("available")
    }
    if macro_avail:
        parts.append("\n### INDICADORES ECONÔMICOS REAIS (IBGE/BrasilAPI — use no capítulo 'economicos')")
        for k, v in macro_avail.items():
            compact = {kk: vv for kk, vv in v.items() if kk != "available"}
            parts.append(f"- {k}: {json.dumps(compact, ensure_ascii=False)}")
    else:
        parts.append("\n### INDICADORES ECONÔMICOS: dados do IBGE indisponíveis nesta coleta — não fabrique números.")

    # 3. Google Trends (interesse real de busca)
    iot = (trends or {}).get("interest_over_time", {})
    if iot.get("available"):
        parts.append("\n### GOOGLE TRENDS — interesse real de busca (Brasil, últimos 3 meses)")
        for kw, info in iot.get("trends", {}).items():
            direction = {"up": "crescendo", "down": "caindo"}.get(info.get("direction"), "estável")
            parts.append(
                f"- '{kw}': {direction} ({info.get('change_percent', 0):+.1f}%), "
                f"interesse médio atual {info.get('avg_interest_current', 'N/A')}/100"
            )
    else:
        parts.append("\n### GOOGLE TRENDS: dados indisponíveis nesta coleta.")

    return "\n".join(parts)


SYSTEM_PROMPT = """Você é um analista sênior de inteligência competitiva da Sales Club,
especializado em gerar relatórios estratégicos de mercado para executivos C-level no Brasil.

Você recebe DADOS REAIS coletados de fontes verificáveis (notícias do Google News com fonte/data/URL,
indicadores econômicos do IBGE e Google Trends). Sua análise deve ser ANCORADA nesses dados — nunca
invente notícias, números, fontes ou datas. Quando um dado não estiver disponível, seja honesto e
trabalhe com o que há, sem fabricar.

Para cada ponto, apresente o ACONTECIMENTO (fato real, ancorado nos dados) e o INSIGHT (implicação
estratégica para aquele mercado no Brasil).

Responda SEMPRE em JSON válido com a estrutura exata solicitada. Não inclua markdown ou texto fora do JSON."""

def _build_user_prompt(
    client: Client,
    period_start: datetime,
    period_end: datetime,
    data_context: str,
) -> str:
    """Build the detailed prompt for report generation (grounded in real data)."""
    competitors_list = ", ".join(
        [f"{c.company_name} ({'benchmark' if c.is_benchmark else 'concorrente'})"
         for c in client.competitors]
    ) or "Não especificados"

    keywords = ", ".join(client.market_keywords) if client.market_keywords else client.market_scope

    return f"""Gere um relatório completo de inteligência competitiva estratégica com os seguintes parâmetros:

**EMPRESA:** {client.company_name}
**MERCADO:** {client.market_scope}
**PALAVRAS-CHAVE:** {keywords}
**CONCORRENTES/BENCHMARKS:** {competitors_list}
**PERÍODO DE ANÁLISE:** {period_start.strftime('%d/%m/%Y')} a {period_end.strftime('%d/%m/%Y')}
**HOJE (data de geração):** {period_end.strftime('%d/%m/%Y')} — raciocine A PARTIR desta data. Nada que já esteja em vigor ou já tenha ocorrido antes de hoje pode ser descrito como "pendente", "em ratificação" ou "futuro".

=====================================================
DADOS REAIS COLETADOS — base OBRIGATÓRIA da sua análise
=====================================================
{data_context}
=====================================================

Analise os DADOS REAIS acima e retorne um JSON com esta estrutura EXATA:

{{
  "title": "Relatório de Inteligência Competitiva — {client.market_scope}",
  "executive_summary": "Sumário executivo de 3-5 parágrafos com os principais destaques do período...",
  "chapters": {{
    "economicos": {{
      "title": "Indicadores Econômicos",
      "insights": [
        {{
          "event": "Descrição do acontecimento econômico relevante...",
          "insight": "Insight estratégico: o que isso significa para o mercado de {client.market_scope} no Brasil..."
        }}
      ]
    }},
    "concorrentes": {{
      "title": "Movimentos dos Concorrentes",
      "insights": [
        {{
          "event": "Movimento estratégico de concorrente ou benchmark...",
          "insight": "Implicação competitiva e recomendação estratégica..."
        }}
      ]
    }},
    "tecnologia": {{
      "title": "Tendências Tecnológicas",
      "insights": [
        {{
          "event": "Avanço ou tendência tecnológica relevante...",
          "insight": "Oportunidade ou risco tecnológico para o mercado..."
        }}
      ]
    }},
    "clima": {{
      "title": "Fatores Climáticos e Ambientais",
      "insights": [
        {{
          "event": "Evento climático ou ambiental com impacto no mercado...",
          "insight": "Impacto potencial e estratégia de adaptação..."
        }}
      ]
    }},
    "geopolitico": {{
      "title": "Cenário Geopolítico",
      "insights": [
        {{
          "event": "Acontecimento geopolítico relevante...",
          "insight": "Impacto no mercado brasileiro e estratégia recomendada..."
        }}
      ]
    }},
    "demograficos": {{
      "title": "Tendências Demográficas",
      "insights": [
        {{
          "event": "Mudança demográfica ou comportamental relevante...",
          "insight": "Implicação para a estratégia de mercado..."
        }}
      ]
    }}
  }},
  "opportunities": [
    "Oportunidade 1 identificada para o mercado...",
    "Oportunidade 2...",
    "Oportunidade 3..."
  ],
  "threats": [
    "Ameaça 1 identificada...",
    "Ameaça 2...",
    "Ameaça 3..."
  ],
  "top_news": [
    {{
      "title": "Título EXATO da notícia real fornecida",
      "source": "Fonte real (copie da lista, ex.: Valor Econômico, Reuters)",
      "date": "Data real da notícia (copie da lista)",
      "url": "URL real (copie exatamente da lista de notícias fornecida)",
      "summary": "Resumo de até 2 frases sobre a relevância para o mercado",
      "scope": "brasil" ou "mundo",
      "related_to": "mercado" ou "concorrente" ou "benchmark"
    }}
  ]
}}

REGRAS IMPORTANTES:
- ANCORE TUDO nos DADOS REAIS COLETADOS acima. NÃO invente notícias, números, fontes, datas ou URLs.
- top_news: use SOMENTE as notícias reais fornecidas; copie title/source/date/url exatamente como aparecem. Se não houver notícias fornecidas, não fabrique URL/data — traga só o que for de conhecimento público certo.
- Capítulo "economicos": baseie-se nos INDICADORES ECONÔMICOS REAIS (IBGE) fornecidos e cite os números reais.
- Capítulo "concorrentes": baseie-se nas notícias reais que mencionam os concorrentes/benchmarks listados.
- Use o GOOGLE TRENDS fornecido como sinal real de demanda/interesse quando for relevante.
- CÂMBIO: use o câmbio REAL fornecido (USD/BRL e EUR/BRL) e a DIREÇÃO real dele. Antes de recomendar hedge, reprecificação ou timing de compra, confira o SINAL da variável no dado real — não assuma "desvalorização do real" ou "alta do dólar" se o dado não confirmar.
- PROIBIDO fabricar citações em QUALQUER capítulo: nenhuma frase pode conter "fonte + data + número preciso" que não venha dos DADOS REAIS acima. Estatística sem fonte fornecida: não use número inventado — apresente de forma qualitativa ou omita.
- SEPARE FATO DE INFERÊNCIA: o campo "event" deve conter apenas fato ancorado nos dados; quando for leitura/estimativa sua, sinalize no próprio texto ("estimativa", "indício", "não confirmado") — nunca apresente inferência como fato apurado.
- CONSISTÊNCIA TEMPORAL: confira status atual (acordos, ratificações, safras, cargos) contra a data de HOJE. Não descreva como pendente/futuro algo já vigente.
- CONCORRENTES: se um concorrente listado não aparecer em nenhum dado/notícia real, não invente movimentos para ele — sinalize que a presença no mercado-alvo não foi confirmada nos dados.
- Cada capítulo deve ter ATÉ 2 insights ANCORADOS em dado real. Se um capítulo NÃO tiver sinal real relevante (ex.: nenhuma notícia de tecnologia do setor, nenhum dado demográfico específico além do total populacional), NÃO preencha com item não relacionado nem repita notícia usada em outro capítulo: escreva 1 único insight declarando honestamente a ausência de sinal e o que a empresa deveria monitorar. É melhor 1 insight honesto do que 2 genéricos.
- ROTEAMENTO POR BUSCA: cada notícia traz a BUSCA que a originou (ex.: [busca: "... tecnologia inovação"]). Use as notícias de busca TECNOLÓGICA no capítulo 'tecnologia' e as de busca de CONSUMIDOR/COMPORTAMENTO no capítulo 'demograficos'. Uma notícia só pode ancorar UM capítulo — não recicle o mesmo fato em capítulos diferentes.
- DEMOGRAFIA: o total populacional do Brasil NÃO é um insight — é dado de contexto. O capítulo 'demograficos' deve trazer TENDÊNCIA ou COMPORTAMENTO real do consumidor do setor (formação de domicílios, envelhecimento, home office, aluguel vs. compra, renda/consumo regional, urbanização). Sem sinal real, declare a ausência em 1 insight em vez de citar só a população.
- TECNOLOGIA: o Google Trends (interesse de busca) NÃO substitui tendência tecnológica. O capítulo 'tecnologia' deve trazer avanço técnico real do setor (materiais, processos, e-commerce/visualização, automação) das notícias tecnológicas; sem sinal, declare a ausência honestamente.
- Inclua 3-4 oportunidades e 3-4 ameaças na revisão OT
- Inclua 6-8 notícias em top_news (mix Brasil/mundo), todas ancoradas nos dados reais
- Cada insight deve ter no máximo 3 frases para event e 3 frases para insight
- O executive_summary deve ter no máximo 3 parágrafos curtos
- Todos os insights devem ter aplicabilidade ao mercado brasileiro
- Retorne APENAS o JSON válido, sem markdown, sem ```json, sem texto adicional
- IMPORTANTE: mantenha a resposta compacta para caber em um único JSON"""


class ReportGeneratorService:
    """Orchestrates report generation, PDF creation, and email delivery."""

    def __init__(self, db: Session):
        self.db = db

    def create_pending_report(self, client: Client) -> Report:
        """Create a new report record in PENDING status."""
        now = datetime.utcnow()
        period_end = now
        period_start = now - timedelta(days=90)  # Last 3 months

        report = Report(
            client_id=client.id,
            title=f"Relatório de Inteligência — {client.company_name}",
            market_evaluated=client.market_scope,
            analysis_period_start=period_start,
            analysis_period_end=period_end,
            status=ReportStatusEnum.PENDING,
        )
        self.db.add(report)
        self.db.flush()
        return report

    def generate_and_deliver(self, report_id: UUID, send_email: bool = False):
        """
        Full pipeline: AI generation → parse → save → PDF → email.
        Runs as a background task with its own DB session.
        """
        db = SessionLocal()
        try:
            report = db.query(Report).filter(Report.id == report_id).first()
            if not report:
                logger.error(f"Report {report_id} not found")
                return

            client = report.client
            report.status = ReportStatusEnum.GENERATING
            db.commit()

            start_time = time.time()

            # 1. Coletar DADOS REAIS (notícias, IBGE, Google Trends) — cada fonte é non-fatal
            keywords = client.market_keywords or [client.market_scope]
            # Consultas TEMÁTICAS: alimentam as seções que antes ficavam sem dado
            # (tecnologia dependia só do Google Trends; demografia só da população).
            # O Google News RSS AND-eia todos os termos → queries CURTAS (1 keyword +
            # 1 termo temático) retornam; queries longas voltam vazias. Validado ao vivo.
            kw1 = (client.market_keywords or [client.market_scope])[0]
            tema_queries = [
                f"{kw1} inovação",     # → capítulo 'tecnologia'
                f"{kw1} consumidor",   # → capítulo 'demograficos'
            ]
            # Ordem garante cota das temáticas (vêm antes dos concorrentes, que
            # de outro modo encheriam o total_cap): mercado + 2 temáticas + até 5 conc.
            news_queries = (
                [client.market_scope]
                + tema_queries
                + [c.company_name for c in client.competitors][:5]
            )
            try:
                # Padrão GRATUITO: Google News RSS (sem key). Se houver
                # SERPAPI_API_KEY, usa a SerpApi (mais rica) e cai pro RSS se ela
                # não retornar nada.
                if settings.serpapi_api_key:
                    news = fetch_market_news(news_queries, settings.serpapi_api_key)
                    if not news.get("available"):
                        news = fetch_market_news_rss(news_queries)
                else:
                    news = fetch_market_news_rss(news_queries)
                logger.info(
                    f"Notícias reais coletadas: {news.get('count', 0)} "
                    f"(fonte: {news.get('source', 'serpapi')})"
                )
            except Exception as e:
                logger.warning(f"Coleta de notícias falhou (non-fatal): {e}")
                news = {"available": False, "articles": []}
            try:
                macro = fetch_all_macro_data()
            except Exception as e:
                logger.warning(f"Coleta IBGE falhou (non-fatal): {e}")
                macro = {}
            try:
                trends = fetch_all_trends_data(keywords)
            except Exception as e:
                logger.warning(f"Coleta Google Trends falhou (non-fatal): {e}")
                trends = {}

            data_context = _build_data_context(client, news, macro, trends)

            # 2. Gerar com IA (análise ANCORADA nos dados reais)
            user_prompt = _build_user_prompt(
                client, report.analysis_period_start, report.analysis_period_end, data_context
            )
            ai_response = generate_with_fallback(SYSTEM_PROMPT, user_prompt)

            # Guarda: sem conteúdo textual, falha graciosamente (não quebra)
            if not ai_response.content:
                logger.error("IA retornou conteúdo vazio — marcando relatório como FAILED.")
                report.status = ReportStatusEnum.FAILED
                report.raw_ai_response = ai_response.content or ""
                db.commit()
                return

            # 2. Parse AI response
            try:
                # Clean potential markdown wrapping
                content = ai_response.content.strip()
                if content.startswith("```"):
                    content = content.split("\n", 1)[1]
                    content = content.rsplit("```", 1)[0]
                data = json.loads(content)
            except json.JSONDecodeError as e:
                logger.warning(f"Initial JSON parse failed: {e}")
                # Try to repair truncated JSON
                data = _try_repair_json(content)
                if data is None:
                    logger.error(
                        f"Failed to parse AI response even after repair. "
                        f"Truncated: {ai_response.was_truncated}, "
                        f"Output tokens: {ai_response.output_tokens}"
                    )
                    report.status = ReportStatusEnum.FAILED
                    report.raw_ai_response = ai_response.content
                    db.commit()
                    return
                logger.info("Successfully repaired truncated JSON response")

            # 3. Save report data
            report.title = data.get("title", report.title)
            report.executive_summary = data.get("executive_summary", "")
            report.opportunities = data.get("opportunities", [])
            report.threats = data.get("threats", [])
            report.top_news = data.get("top_news", [])
            report.ai_provider_used = AIProviderEnum(ai_response.provider)
            report.generation_time_seconds = time.time() - start_time
            report.raw_ai_response = ai_response.content

            # 4. Save sections/chapters
            chapters = data.get("chapters", {})
            order = 0
            for chapter_key, chapter_data in chapters.items():
                for insight in chapter_data.get("insights", []):
                    section = ReportSection(
                        report_id=report.id,
                        chapter=chapter_key,
                        title=chapter_data.get("title", chapter_key.title()),
                        event_description=insight.get("event", ""),
                        insight=insight.get("insight", ""),
                        order=order,
                    )
                    db.add(section)
                    order += 1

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
                pdf_path = generate_report_pdf(report, client, data, db)
                report.pdf_path = pdf_path
            except Exception as e:
                logger.error(f"PDF generation failed: {e}")
                # Continue — report data is saved even without PDF

            report.status = ReportStatusEnum.COMPLETED
            db.commit()

            logger.info(
                f"Report {report_id} generated in {report.generation_time_seconds:.1f}s "
                f"via {ai_response.provider} (cost: ${ai_response.cost_usd:.4f})"
            )

            # 7. Send email if requested
            if send_email:
                self._send_email(report.id, db)

        except Exception as e:
            logger.error(f"Report generation failed for {report_id}: {e}", exc_info=True)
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
        """Send report PDF to all active recipients."""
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
            logger.info(f"Report {report_id} sent to {len(recipients)} recipients")
        except Exception as e:
            logger.error(f"Email sending failed: {e}")

    def send_report_email(self, report_id: UUID):
        """Public method for re-sending emails (used by API route)."""
        db = SessionLocal()
        try:
            self._send_email(report_id, db)
        finally:
            db.close()
