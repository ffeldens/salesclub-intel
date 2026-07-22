"""PDF Generator for Digital Trends Reports.

Sales Club branded with SEO rankings, trend analysis, and competitive digital landscape.
"""

import logging
from datetime import datetime
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor, white
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY, TA_RIGHT
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, KeepTogether, HRFlowable, Flowable,
)
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

# ── Brand Colors ────────────────────────────────────────────────
BRAND_RED = HexColor("#AF0002")
BRAND_BLACK = HexColor("#0C0C0C")
BRAND_GRAY = HexColor("#54595F")
BRAND_WHITE = HexColor("#FAFAFA")
BRAND_WINE = HexColor("#350001")
BRAND_TEAL = HexColor("#6AD1D2")
BRAND_RED_ACCENT = HexColor("#BF2C2D")  # Hover/accent red from brand guide
BRAND_CARD_BG = HexColor("#121316")  # Card background

# Trends-specific colors
TREND_UP = HexColor("#22C55E")
TREND_DOWN = HexColor("#EF4444")
TREND_STABLE = HexColor("#F59E0B")
DIGITAL_BLUE = HexColor("#3B82F6")
DIGITAL_PURPLE = HexColor("#8B5CF6")


class TrendBarChart(Flowable):
    """Horizontal bar chart showing keyword trend changes."""

    def __init__(self, trends: dict, width=160*mm, bar_height=8*mm):
        super().__init__()
        self.trends = trends  # {keyword: {direction, change_percent, ...}}
        self.width = width
        self.bar_height = bar_height
        n = max(len(trends), 1)
        self.height = n * (bar_height + 4*mm) + 10*mm

    def wrap(self, availWidth, availHeight):
        return self.width, self.height

    def draw(self):
        c = self.canv
        y = self.height - 10*mm
        label_w = 50*mm
        bar_area = self.width - label_w - 20*mm
        max_abs = max(abs(t.get("change_percent", 0)) for t in self.trends.values()) or 1

        for kw, trend in self.trends.items():
            change = trend.get("change_percent", 0)
            color = TREND_UP if change > 5 else (TREND_DOWN if change < -5 else TREND_STABLE)

            # Label
            c.setFillColor(HexColor("#333333"))
            c.setFont("Helvetica", 8)
            # Truncate long keywords
            display_kw = kw[:25] + "..." if len(kw) > 25 else kw
            c.drawRightString(label_w - 4*mm, y + 1*mm, display_kw)

            # Bar
            bar_w = (abs(change) / max_abs) * (bar_area * 0.8) if max_abs > 0 else 0
            bar_w = max(bar_w, 2*mm)  # Minimum visible bar
            c.setFillColor(color)
            c.roundRect(label_w, y - 1*mm, bar_w, self.bar_height, 2*mm, fill=1, stroke=0)

            # Value label
            c.setFillColor(color)
            c.setFont("Helvetica-Bold", 8)
            sign = "+" if change > 0 else ""
            c.drawString(label_w + bar_w + 3*mm, y + 1*mm, f"{sign}{change:.1f}%")

            y -= self.bar_height + 4*mm


def _get_trends_styles():
    """Create paragraph styles for trends reports."""
    styles = getSampleStyleSheet()

    for name, conf in {
        "TR_Title": {"font": "Helvetica-Bold", "size": 28, "lead": 34, "color": BRAND_WHITE, "align": TA_LEFT, "after": 6},
        "TR_Subtitle": {"font": "Helvetica", "size": 14, "lead": 18, "color": BRAND_GRAY, "align": TA_LEFT, "after": 4},
        "TR_H1": {"font": "Helvetica-Bold", "size": 22, "lead": 28, "color": BRAND_RED, "before": 10, "after": 4},
        "TR_H2": {"font": "Helvetica-Bold", "size": 16, "lead": 20, "color": BRAND_BLACK, "before": 6, "after": 3},
        "TR_H3": {"font": "Helvetica-Bold", "size": 13, "lead": 17, "color": BRAND_WINE, "before": 4, "after": 2},
        "TR_Body": {"font": "Helvetica", "size": 10.5, "lead": 15, "color": HexColor("#333333"), "align": TA_JUSTIFY, "after": 3},
        "TR_Bullet": {"font": "Helvetica", "size": 10.5, "lead": 14, "color": HexColor("#333333"), "left": 10, "bullet": 4, "before": 1.5, "after": 1.5},
        "TR_Footer": {"font": "Helvetica", "size": 8, "lead": 10, "color": BRAND_GRAY, "align": TA_CENTER},
    }.items():
        styles.add(ParagraphStyle(
            name=name,
            fontName=conf["font"],
            fontSize=conf["size"],
            leading=conf["lead"],
            textColor=conf["color"],
            alignment=conf.get("align", TA_LEFT),
            spaceBefore=conf.get("before", 0) * mm,
            spaceAfter=conf.get("after", 0) * mm,
            leftIndent=conf.get("left", 0) * mm,
            bulletIndent=conf.get("bullet", 0) * mm,
        ))

    return styles


def _priority_color(priority):
    if priority <= 2:
        return BRAND_RED
    elif priority <= 4:
        return TREND_STABLE
    return BRAND_GRAY


def _severity_color(severity):
    s = str(severity).lower()
    if s == "alta":
        return TREND_DOWN
    elif s == "média":
        return TREND_STABLE
    return BRAND_GRAY


def generate_trends_pdf(report, client, data: dict, db) -> str:
    """Generate a branded Digital Trends PDF report."""
    storage_dir = Path(settings.reports_storage_path) / str(client.id)
    storage_dir.mkdir(parents=True, exist_ok=True)

    filename = f"trends_{client.company_name.replace(' ', '_')}_{datetime.utcnow().strftime('%Y-%m')}.pdf"
    filepath = storage_dir / filename

    styles = _get_trends_styles()
    elements = []

    # ── COVER PAGE ─────────────────────────────────────────────
    elements.append(Spacer(1, 60*mm))
    elements.append(Paragraph("SALES CLUB", styles["TR_Title"]))
    elements.append(Paragraph("DIGITAL TRENDS", styles["TR_Title"]))
    elements.append(Spacer(1, 10*mm))
    elements.append(HRFlowable(width="40%", thickness=2, color=DIGITAL_BLUE, spaceBefore=2*mm, spaceAfter=6*mm))
    elements.append(Paragraph("Relatório de Tendências Digitais e SEO Competitivo", styles["TR_Subtitle"]))
    elements.append(Paragraph(
        f"<b>{client.company_name}</b> — {client.market_scope}",
        ParagraphStyle(name="cover_mkt_tr", fontName="Helvetica-Bold", fontSize=16,
                       leading=20, textColor=DIGITAL_BLUE, spaceAfter=8*mm),
    ))
    elements.append(Paragraph(
        f"Gerado em: {datetime.utcnow().strftime('%d/%m/%Y às %H:%M UTC')}",
        styles["TR_Subtitle"],
    ))
    elements.append(PageBreak())

    # ── TOC ────────────────────────────────────────────────────
    elements.append(Paragraph("Índice", styles["TR_H1"]))
    elements.append(Spacer(1, 4*mm))
    for item in [
        "1. Sumário Executivo",
        "2. Panorama de Buscas (Search Landscape)",
        "3. Análise de Tendências (Google Trends)",
        "4. Análise Competitiva Digital",
        "5. Oportunidades de Conteúdo",
        "6. Ameaças Digitais",
        "7. Presença em IA Generativa (GEO)",
        "8. Recomendações Estratégicas",
    ]:
        elements.append(Paragraph(item, styles["TR_Body"]))
    elements.append(PageBreak())

    # ── EXECUTIVE SUMMARY ──────────────────────────────────────
    elements.append(Paragraph("Sumário Executivo", styles["TR_H1"]))
    elements.append(HRFlowable(width="100%", thickness=1, color=DIGITAL_BLUE, spaceBefore=1*mm, spaceAfter=4*mm))

    summary = data.get("executive_summary", "")
    for p in summary.split("\n\n"):
        if p.strip():
            elements.append(Paragraph(p.strip(), styles["TR_Body"]))
    elements.append(Spacer(1, 8*mm))

    # ── SEARCH LANDSCAPE ───────────────────────────────────────
    landscape = data.get("search_landscape", {})
    if landscape:
        elements.append(Paragraph("Panorama de Buscas", styles["TR_H1"]))
        elements.append(HRFlowable(width="100%", thickness=1.5, color=DIGITAL_BLUE, spaceBefore=1*mm, spaceAfter=4*mm))

        if landscape.get("overview"):
            elements.append(Paragraph(landscape["overview"], styles["TR_Body"]))

        if landscape.get("total_search_volume_trend"):
            elements.append(Paragraph(
                f"<b>Tendência de volume de busca:</b> {landscape['total_search_volume_trend']}",
                styles["TR_Body"],
            ))

        # Dominant players
        players = landscape.get("dominant_players", [])
        if players:
            elements.append(Paragraph("Principais Players Digitais", styles["TR_H2"]))
            for p in players:
                strength = p.get("strength", "")
                color_map = {"Alta": "#22C55E", "Média": "#F59E0B", "Baixa": "#EF4444"}
                elements.append(KeepTogether([
                    Paragraph(
                        f"<b>{p.get('domain', '')}</b> — Força: <font color='{color_map.get(strength, '#666')}'><b>{strength}</b></font>",
                        styles["TR_Body"],
                    ),
                    Paragraph(p.get("analysis", ""), ParagraphStyle(
                        name=f"pl_{p.get('domain','')}",
                        fontName="Helvetica", fontSize=9.5, leading=13,
                        textColor=BRAND_GRAY, leftIndent=8*mm, spaceAfter=3*mm,
                    )),
                ]))

        # Keyword opportunities
        kw_opps = landscape.get("keyword_opportunities", [])
        if kw_opps:
            elements.append(Paragraph("Oportunidades de Keywords", styles["TR_H2"]))
            opp_header = ["Keyword", "Dificuldade", "Tipo", "Recomendação"]
            opp_rows = [opp_header]
            for opp in kw_opps:
                opp_rows.append([
                    Paragraph(str(opp.get("keyword", "")), styles["TR_Body"]),
                    Paragraph(str(opp.get("current_difficulty", "")), styles["TR_Body"]),
                    Paragraph(str(opp.get("opportunity_type", "")), styles["TR_Body"]),
                    Paragraph(str(opp.get("recommendation", "")), styles["TR_Body"]),
                ])
            opp_table = Table(opp_rows, colWidths=[35*mm, 25*mm, 35*mm, 70*mm])
            opp_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), DIGITAL_BLUE),
                ("TEXTCOLOR", (0, 0), (-1, 0), white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("PADDING", (0, 0), (-1, -1), 4),
                ("GRID", (0, 0), (-1, -1), 0.5, HexColor("#E0E0E0")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]))
            elements.append(opp_table)

        elements.append(Spacer(1, 8*mm))

    # ── TREND ANALYSIS ─────────────────────────────────────────
    trend_analysis = data.get("trend_analysis", {})
    if trend_analysis:
        elements.append(Paragraph("Análise de Tendências", styles["TR_H1"]))
        elements.append(HRFlowable(width="100%", thickness=1.5, color=TREND_UP, spaceBefore=1*mm, spaceAfter=4*mm))

        # Rising topics
        rising = trend_analysis.get("rising_topics", [])
        if rising:
            elements.append(Paragraph("📈 Temas em Ascensão", styles["TR_H2"]))
            for topic in rising:
                elements.append(KeepTogether([
                    Paragraph(f"<b>{topic.get('topic', '')}</b>", styles["TR_H3"]),
                    Paragraph(f"<i>Sinal:</i> {topic.get('growth_signal', '')}", styles["TR_Body"]),
                    Paragraph(f"<i>Relevância:</i> {topic.get('relevance', '')}", styles["TR_Body"]),
                    Paragraph(f"<i>Ação:</i> {topic.get('action', '')}", styles["TR_Body"]),
                ]))

        # Declining topics
        declining = trend_analysis.get("declining_topics", [])
        if declining:
            elements.append(Spacer(1, 4*mm))
            elements.append(Paragraph("📉 Temas em Declínio", styles["TR_H2"]))
            for topic in declining:
                elements.append(KeepTogether([
                    Paragraph(f"<b>{topic.get('topic', '')}</b>", styles["TR_H3"]),
                    Paragraph(f"{topic.get('signal', '')} — {topic.get('implication', '')}", styles["TR_Body"]),
                ]))

        # Seasonal patterns
        seasonal = trend_analysis.get("seasonal_patterns", [])
        if seasonal:
            elements.append(Spacer(1, 4*mm))
            elements.append(Paragraph("🔄 Padrões Sazonais", styles["TR_H2"]))
            for pattern in seasonal:
                elements.append(Paragraph(f"<bullet>&bull;</bullet> {pattern}", styles["TR_Bullet"]))

        elements.append(Spacer(1, 8*mm))

    # ── COMPETITIVE DIGITAL ANALYSIS ───────────────────────────
    competitors = data.get("competitive_digital_analysis", [])
    if competitors:
        elements.append(Paragraph("Análise Competitiva Digital", styles["TR_H1"]))
        elements.append(HRFlowable(width="100%", thickness=1.5, color=DIGITAL_PURPLE, spaceBefore=1*mm, spaceAfter=4*mm))

        for comp in competitors:
            strength = comp.get("digital_strength", "?")
            elements.append(KeepTogether([
                Paragraph(
                    f"<b>{comp.get('competitor', '')}</b> ({comp.get('domain', '')}) — "
                    f"Força Digital: <b>{strength}/10</b>",
                    styles["TR_H3"],
                ),
                Paragraph(f"<b>SEO:</b> {comp.get('seo_position', '')}", styles["TR_Body"]),
                Paragraph(f"<b>Conteúdo:</b> {comp.get('content_strategy', '')}", styles["TR_Body"]),
                Paragraph(f"<b>Mídia paga:</b> {comp.get('paid_presence', '')}", styles["TR_Body"]),
                Paragraph(f"<b>Diferencial:</b> {comp.get('key_differentiator', '')}", styles["TR_Body"]),
                Spacer(1, 3*mm),
            ]))

        elements.append(Spacer(1, 8*mm))

    # ── CONTENT OPPORTUNITIES ──────────────────────────────────
    content_opps = data.get("content_opportunities", [])
    if content_opps:
        elements.append(Paragraph("Oportunidades de Conteúdo", styles["TR_H1"]))
        elements.append(HRFlowable(width="100%", thickness=1.5, color=TREND_UP, spaceBefore=1*mm, spaceAfter=4*mm))

        for i, opp in enumerate(content_opps, 1):
            impact = opp.get("estimated_impact", "")
            impact_color = {"Alto": "#22C55E", "Médio": "#F59E0B", "Baixo": "#999"}.get(impact, "#666")
            kws = ", ".join(opp.get("target_keywords", []))
            elements.append(KeepTogether([
                Paragraph(
                    f"<b>{i}. {opp.get('title', '')}</b> "
                    f"[{opp.get('type', '')}] — "
                    f"Impacto: <font color='{impact_color}'><b>{impact}</b></font>",
                    styles["TR_Body"],
                ),
                Paragraph(opp.get("description", ""), styles["TR_Body"]),
                Paragraph(f"<i>Keywords-alvo:</i> {kws}", ParagraphStyle(
                    name=f"kw_{i}", fontName="Helvetica", fontSize=9,
                    leading=12, textColor=DIGITAL_BLUE, leftIndent=8*mm, spaceAfter=4*mm,
                )),
            ]))

        elements.append(Spacer(1, 8*mm))

    # ── DIGITAL THREATS ────────────────────────────────────────
    threats = data.get("digital_threats", [])
    if threats:
        elements.append(Paragraph("Ameaças Digitais", styles["TR_H1"]))
        elements.append(HRFlowable(width="100%", thickness=1.5, color=TREND_DOWN, spaceBefore=1*mm, spaceAfter=4*mm))

        for threat in threats:
            severity = threat.get("severity", "")
            sev_color = {"Alta": "#EF4444", "Média": "#F59E0B", "Baixa": "#999"}.get(severity, "#666")
            elements.append(KeepTogether([
                Paragraph(
                    f"<b>{threat.get('threat', '')}</b> — "
                    f"Severidade: <font color='{sev_color}'><b>{severity}</b></font>",
                    styles["TR_Body"],
                ),
                Paragraph(threat.get("description", ""), styles["TR_Body"]),
                Paragraph(f"<i>Mitigação:</i> {threat.get('mitigation', '')}", ParagraphStyle(
                    name=f"mit_{threat.get('threat','')[:10]}",
                    fontName="Helvetica", fontSize=9.5, leading=13,
                    textColor=BRAND_GRAY, leftIndent=8*mm, spaceAfter=4*mm,
                )),
            ]))

        elements.append(Spacer(1, 8*mm))

    # ── GEO — GENERATIVE ENGINE OPTIMIZATION ──────────────────
    geo = data.get("geo_analysis", {})
    if geo:
        elements.append(Paragraph("Presença em IA Generativa (GEO)", styles["TR_H1"]))
        elements.append(HRFlowable(width="100%", thickness=1.5, color=DIGITAL_PURPLE, spaceBefore=1*mm, spaceAfter=4*mm))

        # Visibility score badge
        score = geo.get("client_visibility_score", 0)
        score_color = "#22C55E" if score >= 7 else ("#F59E0B" if score >= 4 else "#EF4444")
        elements.append(Paragraph(
            f"<b>Visibility Score:</b> <font color='{score_color}' size='14'><b>{score}/10</b></font>",
            styles["TR_Body"],
        ))
        elements.append(Spacer(1, 3*mm))

        # Overview
        overview = geo.get("overview", "")
        if overview:
            elements.append(Paragraph(overview, styles["TR_Body"]))

        # Findings (handle both dict and string formats from AI)
        findings = geo.get("findings", [])
        if findings:
            elements.append(Spacer(1, 3*mm))
            elements.append(Paragraph("Achados por Entidade", styles["TR_H2"]))
            for idx, f in enumerate(findings):
                if isinstance(f, str):
                    elements.append(Paragraph(f"<bullet>&bull;</bullet> {f}", styles["TR_Bullet"]))
                else:
                    vis = f.get("visibility", "")
                    vis_color = {"alta": "#22C55E", "média": "#F59E0B", "baixa": "#EF4444", "ausente": "#EF4444"}.get(
                        vis.lower() if vis else "", "#666"
                    )
                    elements.append(KeepTogether([
                        Paragraph(
                            f"<b>{f.get('entity', '')}</b> — "
                            f"Visibilidade: <font color='{vis_color}'><b>{vis}</b></font>",
                            styles["TR_Body"],
                        ),
                        Paragraph(f.get("implication", ""), ParagraphStyle(
                            name=f"geo_f_{idx}",
                            fontName="Helvetica", fontSize=9.5, leading=13,
                            textColor=BRAND_GRAY, leftIndent=8*mm, spaceAfter=3*mm,
                        )),
                    ]))

        # Optimization actions (handle both dict and string formats from AI)
        actions = geo.get("optimization_actions", [])
        if actions:
            elements.append(Spacer(1, 3*mm))
            elements.append(Paragraph("Ações de Otimização para IA", styles["TR_H2"]))
            for i, act in enumerate(actions, 1):
                if isinstance(act, str):
                    # AI returned plain strings instead of dicts
                    elements.append(Paragraph(
                        f"<b>{i}.</b> {act}",
                        styles["TR_Body"],
                    ))
                else:
                    priority = act.get("priority", "")
                    pri_color = {"alta": "#EF4444", "média": "#F59E0B", "baixa": "#22C55E"}.get(
                        priority.lower() if priority else "", "#666"
                    )
                    elements.append(KeepTogether([
                        Paragraph(
                            f"<b>{i}. {act.get('action', '')}</b> — "
                            f"Prioridade: <font color='{pri_color}'><b>{priority}</b></font>",
                            styles["TR_Body"],
                        ),
                        Paragraph(
                            f"<i>Impacto esperado:</i> {act.get('expected_impact', '')}",
                            ParagraphStyle(
                                name=f"geo_a_{i}",
                                fontName="Helvetica", fontSize=9.5, leading=13,
                                textColor=DIGITAL_PURPLE, leftIndent=8*mm, spaceAfter=4*mm,
                            ),
                        ),
                    ]))

        elements.append(Spacer(1, 8*mm))

    # ── RECOMMENDATIONS ────────────────────────────────────────
    recommendations = data.get("recommendations", [])
    if recommendations:
        elements.append(Paragraph("Recomendações Estratégicas", styles["TR_H1"]))
        elements.append(HRFlowable(width="100%", thickness=1.5, color=BRAND_RED, spaceBefore=1*mm, spaceAfter=4*mm))

        # Sort by priority
        recs_sorted = sorted(recommendations, key=lambda r: r.get("priority", 99))
        for rec in recs_sorted:
            priority = rec.get("priority", "?")
            area = rec.get("area", "")
            effort = rec.get("effort", "")
            effort_color = {"Alto": "#EF4444", "Médio": "#F59E0B", "Baixo": "#22C55E"}.get(effort, "#666")

            elements.append(KeepTogether([
                Paragraph(
                    f"<b>#{priority} [{area}] {rec.get('title', '')}</b> "
                    f"— Esforço: <font color='{effort_color}'><b>{effort}</b></font>",
                    styles["TR_Body"],
                ),
                Paragraph(rec.get("description", ""), styles["TR_Body"]),
                Paragraph(f"<i>Impacto esperado:</i> {rec.get('expected_impact', '')}", ParagraphStyle(
                    name=f"rec_{priority}",
                    fontName="Helvetica", fontSize=9.5, leading=13,
                    textColor=TREND_UP, leftIndent=8*mm, spaceAfter=5*mm,
                )),
            ]))

    # ── DISCLAIMER ──────────────────────────────────────────────
    elements.append(Spacer(1, 20*mm))
    elements.append(HRFlowable(width="60%", thickness=1, color=BRAND_GRAY, spaceBefore=4*mm, spaceAfter=4*mm))
    elements.append(Paragraph(
        "Este relatório de tendências digitais foi gerado combinando dados reais "
        "(Google Trends, rankings de busca, análise de visibilidade em IA generativa) "
        "com síntese por inteligência artificial. "
        "Posições de ranking, volumes e menções em IA podem variar. Distribuição restrita.",
        ParagraphStyle(name="disclaimer_tr", fontName="Helvetica", fontSize=8,
                       leading=11, textColor=BRAND_GRAY, alignment=TA_CENTER),
    ))
    elements.append(Spacer(1, 4*mm))
    elements.append(Paragraph(
        f"© {datetime.utcnow().year} Sales Club Intelligence — salesclube.com.br",
        styles["TR_Footer"],
    ))

    # ── BUILD PDF ──────────────────────────────────────────────
    def on_first_page(canvas_obj, doc):
        width, height = A4
        canvas_obj.setFillColor(BRAND_BLACK)
        canvas_obj.rect(0, 0, width, height, fill=1, stroke=0)
        canvas_obj.setFillColor(DIGITAL_BLUE)
        canvas_obj.rect(0, height - 6*mm, width, 6*mm, fill=1, stroke=0)
        canvas_obj.setFillColor(BRAND_GRAY)
        canvas_obj.setFont("Helvetica", 9)
        canvas_obj.drawCentredString(width / 2, 15*mm, "salesclube.com.br")

    def on_later_pages(canvas_obj, doc):
        width, height = A4
        canvas_obj.setFillColor(DIGITAL_BLUE)
        canvas_obj.rect(0, height - 3*mm, width, 3*mm, fill=1, stroke=0)
        canvas_obj.setFillColor(BRAND_GRAY)
        canvas_obj.setFont("Helvetica", 7)
        canvas_obj.drawRightString(width - 15*mm, height - 10*mm, "SALES CLUB — DIGITAL TRENDS")
        canvas_obj.drawString(15*mm, height - 10*mm, client.company_name.upper())
        canvas_obj.setStrokeColor(HexColor("#E0E0E0"))
        canvas_obj.setLineWidth(0.5)
        canvas_obj.line(15*mm, 14*mm, width - 15*mm, 14*mm)
        canvas_obj.setFillColor(BRAND_GRAY)
        canvas_obj.setFont("Helvetica", 7.5)
        canvas_obj.drawString(15*mm, 8*mm, f"Confidencial — {client.company_name}")
        canvas_obj.drawRightString(width - 15*mm, 8*mm, f"Pág. {doc.page}")
        canvas_obj.drawCentredString(width / 2, 8*mm, "salesclube.com.br")

    doc = SimpleDocTemplate(
        str(filepath), pagesize=A4,
        topMargin=18*mm, bottomMargin=20*mm, leftMargin=15*mm, rightMargin=15*mm,
        title=report.title, author="Sales Club Intelligence",
    )

    doc.build(elements, onFirstPage=on_first_page, onLaterPages=on_later_pages)
    logger.info(f"Trends PDF generated: {filepath}")
    return str(filepath)
