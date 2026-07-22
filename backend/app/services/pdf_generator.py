"""PDF Report Generator — Sales Club branded market intelligence reports.

Uses ReportLab for PDF generation with Sales Club brand colors,
Heebo font, and professional layout.
"""

import os
import logging
from datetime import datetime
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm, cm
from reportlab.lib.colors import HexColor, white, black
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, KeepTogether, HRFlowable,
)
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()

# ── Sales Club Brand Colors ────────────────────────────────────
BRAND_RED = HexColor("#AF0002")
BRAND_RED_LOGO = HexColor("#FA0100")
BRAND_BLACK = HexColor("#0C0C0C")
BRAND_BLACK_CARD = HexColor("#121316")
BRAND_GRAY = HexColor("#54595F")
BRAND_WHITE = HexColor("#FAFAFA")
BRAND_WINE = HexColor("#350001")
BRAND_TEAL = HexColor("#6AD1D2")
ACCENT_DARK = HexColor("#1F2124")

# ── Chapter Configs ────────────────────────────────────────────
CHAPTER_CONFIG = {
    "economicos": {"icon": "📊", "color": BRAND_RED},
    "concorrentes": {"icon": "🎯", "color": HexColor("#BF2C2D")},
    "tecnologia": {"icon": "⚡", "color": HexColor("#6AD1D2")},
    "clima": {"icon": "🌍", "color": HexColor("#4CAF50")},
    "geopolitico": {"icon": "🏛️", "color": HexColor("#FF9800")},
    "demograficos": {"icon": "👥", "color": HexColor("#9C27B0")},
}


def _get_styles():
    """Create Sales Club branded paragraph styles."""
    styles = getSampleStyleSheet()

    styles.add(ParagraphStyle(
        name="SC_Title",
        fontName="Helvetica-Bold",
        fontSize=28,
        leading=34,
        textColor=BRAND_WHITE,
        alignment=TA_LEFT,
        spaceAfter=6 * mm,
    ))
    styles.add(ParagraphStyle(
        name="SC_Subtitle",
        fontName="Helvetica",
        fontSize=14,
        leading=18,
        textColor=BRAND_GRAY,
        alignment=TA_LEFT,
        spaceAfter=4 * mm,
    ))
    styles.add(ParagraphStyle(
        name="SC_H1",
        fontName="Helvetica-Bold",
        fontSize=22,
        leading=28,
        textColor=BRAND_RED,
        spaceBefore=10 * mm,
        spaceAfter=4 * mm,
    ))
    styles.add(ParagraphStyle(
        name="SC_H2",
        fontName="Helvetica-Bold",
        fontSize=16,
        leading=20,
        textColor=BRAND_BLACK,
        spaceBefore=6 * mm,
        spaceAfter=3 * mm,
    ))
    styles.add(ParagraphStyle(
        name="SC_H3",
        fontName="Helvetica-Bold",
        fontSize=13,
        leading=17,
        textColor=BRAND_WINE,
        spaceBefore=4 * mm,
        spaceAfter=2 * mm,
    ))
    styles.add(ParagraphStyle(
        name="SC_Body",
        fontName="Helvetica",
        fontSize=10.5,
        leading=15,
        textColor=HexColor("#333333"),
        alignment=TA_JUSTIFY,
        spaceAfter=3 * mm,
    ))
    styles.add(ParagraphStyle(
        name="SC_BodyWhite",
        fontName="Helvetica",
        fontSize=10.5,
        leading=15,
        textColor=BRAND_WHITE,
        alignment=TA_JUSTIFY,
        spaceAfter=3 * mm,
    ))
    styles.add(ParagraphStyle(
        name="SC_Event",
        fontName="Helvetica-Bold",
        fontSize=10.5,
        leading=14,
        textColor=BRAND_BLACK,
        spaceBefore=2 * mm,
        spaceAfter=1 * mm,
    ))
    styles.add(ParagraphStyle(
        name="SC_Insight",
        fontName="Helvetica",
        fontSize=10,
        leading=14,
        textColor=BRAND_GRAY,
        leftIndent=8 * mm,
        spaceBefore=1 * mm,
        spaceAfter=4 * mm,
    ))
    styles.add(ParagraphStyle(
        name="SC_BulletRed",
        fontName="Helvetica",
        fontSize=10.5,
        leading=14,
        textColor=HexColor("#333333"),
        leftIndent=10 * mm,
        bulletIndent=4 * mm,
        spaceBefore=1.5 * mm,
        spaceAfter=1.5 * mm,
    ))
    styles.add(ParagraphStyle(
        name="SC_NewsTitle",
        fontName="Helvetica-Bold",
        fontSize=10,
        leading=13,
        textColor=BRAND_BLACK,
        spaceAfter=1 * mm,
    ))
    styles.add(ParagraphStyle(
        name="SC_NewsMeta",
        fontName="Helvetica",
        fontSize=8.5,
        leading=11,
        textColor=BRAND_GRAY,
        spaceAfter=1 * mm,
    ))
    styles.add(ParagraphStyle(
        name="SC_NewsBody",
        fontName="Helvetica",
        fontSize=9.5,
        leading=13,
        textColor=HexColor("#444444"),
        spaceAfter=4 * mm,
    ))
    styles.add(ParagraphStyle(
        name="SC_Footer",
        fontName="Helvetica",
        fontSize=8,
        leading=10,
        textColor=BRAND_GRAY,
        alignment=TA_CENTER,
    ))

    return styles


class SalesClubPDFTemplate(canvas.Canvas):
    """Custom canvas with Sales Club header/footer on every page."""

    def __init__(self, *args, **kwargs):
        self.report_title = kwargs.pop("report_title", "")
        self.company_name = kwargs.pop("company_name", "")
        super().__init__(*args, **kwargs)
        self._pages = []

    def showPage(self):
        self._pages.append(dict(self.__dict__))
        super().showPage()

    def save(self):
        num_pages = len(self._pages)
        for i, page in enumerate(self._pages):
            self.__dict__.update(page)
            self._draw_header()
            self._draw_footer(i + 1, num_pages)
            super().showPage()
        super().save()

    def _draw_header(self):
        """Draw Sales Club branded header bar."""
        width, height = A4
        # Red accent line at top
        self.setFillColor(BRAND_RED)
        self.rect(0, height - 4 * mm, width, 4 * mm, fill=1, stroke=0)
        # Company indicator
        self.setFillColor(BRAND_GRAY)
        self.setFont("Helvetica", 7)
        self.drawRightString(width - 15 * mm, height - 12 * mm, f"SALES CLUB INTELLIGENCE")

    def _draw_footer(self, page_num, total_pages):
        """Draw footer with page number and branding."""
        width, _ = A4
        # Bottom line
        self.setStrokeColor(HexColor("#E0E0E0"))
        self.setLineWidth(0.5)
        self.line(15 * mm, 12 * mm, width - 15 * mm, 12 * mm)
        # Page number
        self.setFillColor(BRAND_GRAY)
        self.setFont("Helvetica", 8)
        self.drawString(15 * mm, 7 * mm, f"Confidencial — {self.company_name}")
        self.drawRightString(width - 15 * mm, 7 * mm, f"{page_num}/{total_pages}")
        self.drawCentredString(width / 2, 7 * mm, "salesclube.com.br")


def generate_report_pdf(report, client, data: dict, db) -> str:
    """
    Generate a branded PDF report and return the file path.

    Args:
        report: Report SQLAlchemy object
        client: Client SQLAlchemy object
        data: Parsed AI response dict
        db: Database session
    Returns:
        str: Path to generated PDF file
    """
    # Ensure storage directory exists
    storage_dir = Path(settings.reports_storage_path) / str(client.id)
    storage_dir.mkdir(parents=True, exist_ok=True)

    filename = f"relatorio_{client.company_name.replace(' ', '_')}_{report.analysis_period_end.strftime('%Y-%m')}.pdf"
    filepath = storage_dir / filename

    styles = _get_styles()
    elements = []

    # ── COVER PAGE ─────────────────────────────────────────────
    elements.append(Spacer(1, 60 * mm))
    elements.append(Paragraph("SALES CLUB", styles["SC_Title"]))
    elements.append(Paragraph("INTELLIGENCE", styles["SC_Title"]))
    elements.append(Spacer(1, 10 * mm))

    elements.append(HRFlowable(
        width="40%", thickness=2, color=BRAND_RED,
        spaceBefore=2 * mm, spaceAfter=6 * mm,
    ))

    elements.append(Paragraph(
        f"Relatório de Inteligência Competitiva",
        styles["SC_Subtitle"],
    ))
    elements.append(Paragraph(
        f"<b>{client.company_name}</b> — {client.market_scope}",
        ParagraphStyle(
            name="cover_market",
            fontName="Helvetica-Bold",
            fontSize=16,
            leading=20,
            textColor=BRAND_RED,
            spaceAfter=8 * mm,
        ),
    ))
    elements.append(Paragraph(
        f"Período: {report.analysis_period_start.strftime('%d/%m/%Y')} a {report.analysis_period_end.strftime('%d/%m/%Y')}",
        styles["SC_Subtitle"],
    ))
    elements.append(Paragraph(
        f"Gerado em: {datetime.utcnow().strftime('%d/%m/%Y às %H:%M UTC')}",
        styles["SC_Subtitle"],
    ))

    elements.append(PageBreak())

    # ── TABLE OF CONTENTS (simplified) ─────────────────────────
    elements.append(Paragraph("Índice", styles["SC_H1"]))
    elements.append(Spacer(1, 4 * mm))

    toc_items = [
        "1. Sumário Executivo",
        "2. Indicadores Econômicos",
        "3. Movimentos dos Concorrentes",
        "4. Tendências Tecnológicas",
        "5. Fatores Climáticos e Ambientais",
        "6. Cenário Geopolítico",
        "7. Tendências Demográficas",
        "8. Revisão OT — Oportunidades e Ameaças",
        "9. Principais Notícias",
    ]
    for item in toc_items:
        elements.append(Paragraph(item, styles["SC_Body"]))

    elements.append(PageBreak())

    # ── EXECUTIVE SUMMARY ──────────────────────────────────────
    elements.append(Paragraph("Sumário Executivo", styles["SC_H1"]))
    elements.append(HRFlowable(
        width="100%", thickness=1, color=BRAND_RED,
        spaceBefore=1 * mm, spaceAfter=4 * mm,
    ))

    # Market & period info box
    info_data = [
        ["Mercado Avaliado", client.market_scope],
        ["Período de Análise", f"{report.analysis_period_start.strftime('%d/%m/%Y')} a {report.analysis_period_end.strftime('%d/%m/%Y')}"],
        ["Empresa", client.company_name],
    ]
    info_table = Table(info_data, colWidths=[45 * mm, 120 * mm])
    info_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), HexColor("#F5F5F5")),
        ("TEXTCOLOR", (0, 0), (0, -1), BRAND_RED),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("PADDING", (0, 0), (-1, -1), 6),
        ("GRID", (0, 0), (-1, -1), 0.5, HexColor("#E0E0E0")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    elements.append(info_table)
    elements.append(Spacer(1, 6 * mm))

    summary_text = data.get("executive_summary", "Sumário não disponível.")
    for paragraph in summary_text.split("\n\n"):
        if paragraph.strip():
            elements.append(Paragraph(paragraph.strip(), styles["SC_Body"]))

    elements.append(PageBreak())

    # ── CHAPTERS ───────────────────────────────────────────────
    chapters = data.get("chapters", {})
    chapter_order = ["economicos", "concorrentes", "tecnologia", "clima", "geopolitico", "demograficos"]

    for chapter_key in chapter_order:
        chapter_data = chapters.get(chapter_key, {})
        if not chapter_data:
            continue

        config = CHAPTER_CONFIG.get(chapter_key, {"icon": "📋", "color": BRAND_RED})
        title = chapter_data.get("title", chapter_key.title())
        insights = chapter_data.get("insights", [])

        # Chapter header
        elements.append(Paragraph(
            f'{config["icon"]} {title}',
            styles["SC_H1"],
        ))
        elements.append(HRFlowable(
            width="100%", thickness=1.5, color=config["color"],
            spaceBefore=1 * mm, spaceAfter=4 * mm,
        ))

        for i, insight in enumerate(insights, 1):
            event = insight.get("event", "")
            insight_text = insight.get("insight", "")

            # Event block
            elements.append(KeepTogether([
                Paragraph(f"<b>Acontecimento {i}:</b> {event}", styles["SC_Event"]),
                Paragraph(f"<i>💡 Insight:</i> {insight_text}", styles["SC_Insight"]),
            ]))

        elements.append(PageBreak())

    # ── OT REVIEW (Opportunities & Threats) ────────────────────
    elements.append(Paragraph("Revisão OT — Oportunidades e Ameaças", styles["SC_H1"]))
    elements.append(HRFlowable(
        width="100%", thickness=1.5, color=BRAND_RED,
        spaceBefore=1 * mm, spaceAfter=6 * mm,
    ))

    # Opportunities
    elements.append(Paragraph("🟢 Oportunidades", styles["SC_H2"]))
    for opp in data.get("opportunities", []):
        elements.append(Paragraph(
            f"<bullet>&bull;</bullet> {opp}",
            styles["SC_BulletRed"],
        ))

    elements.append(Spacer(1, 6 * mm))

    # Threats
    elements.append(Paragraph("🔴 Ameaças", styles["SC_H2"]))
    for threat in data.get("threats", []):
        elements.append(Paragraph(
            f"<bullet>&bull;</bullet> {threat}",
            styles["SC_BulletRed"],
        ))

    elements.append(PageBreak())

    # ── TOP NEWS ───────────────────────────────────────────────
    elements.append(Paragraph("Principais Notícias", styles["SC_H1"]))
    elements.append(HRFlowable(
        width="100%", thickness=1.5, color=BRAND_RED,
        spaceBefore=1 * mm, spaceAfter=4 * mm,
    ))

    # Separate Brazil and World news
    news_items = data.get("top_news", [])
    brazil_news = [n for n in news_items if n.get("scope", "").lower() == "brasil"]
    world_news = [n for n in news_items if n.get("scope", "").lower() != "brasil"]

    for section_title, news_list in [("🇧🇷 Brasil", brazil_news), ("🌎 Mundo", world_news)]:
        if news_list:
            elements.append(Paragraph(section_title, styles["SC_H2"]))
            for news in news_list:
                scope_tag = news.get("related_to", "mercado").upper()
                elements.append(KeepTogether([
                    Paragraph(f"[{scope_tag}] {news.get('title', '')}", styles["SC_NewsTitle"]),
                    Paragraph(
                        f"{news.get('source', 'N/A')} — {news.get('date', 'N/A')}",
                        styles["SC_NewsMeta"],
                    ),
                    Paragraph(news.get("summary", ""), styles["SC_NewsBody"]),
                ]))

    # ── DISCLAIMER / FOOTER PAGE ───────────────────────────────
    elements.append(Spacer(1, 20 * mm))
    elements.append(HRFlowable(
        width="60%", thickness=1, color=BRAND_GRAY,
        spaceBefore=4 * mm, spaceAfter=4 * mm,
    ))
    elements.append(Paragraph(
        "Este relatório foi gerado por inteligência artificial como ferramenta de apoio à "
        "tomada de decisão. As informações e insights apresentados devem ser validados "
        "pela equipe de gestão antes de ações estratégicas. Distribuição restrita aos "
        "destinatários autorizados.",
        ParagraphStyle(
            name="disclaimer",
            fontName="Helvetica",
            fontSize=8,
            leading=11,
            textColor=BRAND_GRAY,
            alignment=TA_CENTER,
        ),
    ))
    elements.append(Spacer(1, 4 * mm))
    elements.append(Paragraph(
        f"© {datetime.utcnow().year} Sales Club Intelligence — salesclube.com.br",
        styles["SC_Footer"],
    ))

    # ── BUILD PDF ──────────────────────────────────────────────
    def on_first_page(canvas_obj, doc):
        """Custom first page — dark background cover."""
        width, height = A4
        canvas_obj.setFillColor(BRAND_BLACK)
        canvas_obj.rect(0, 0, width, height, fill=1, stroke=0)
        # Red accent bar
        canvas_obj.setFillColor(BRAND_RED)
        canvas_obj.rect(0, height - 6 * mm, width, 6 * mm, fill=1, stroke=0)
        # Bottom branding
        canvas_obj.setFillColor(BRAND_GRAY)
        canvas_obj.setFont("Helvetica", 9)
        canvas_obj.drawCentredString(width / 2, 15 * mm, "salesclube.com.br")

    def on_later_pages(canvas_obj, doc):
        """Header and footer for content pages."""
        width, height = A4
        # Red top accent
        canvas_obj.setFillColor(BRAND_RED)
        canvas_obj.rect(0, height - 3 * mm, width, 3 * mm, fill=1, stroke=0)
        # Header text
        canvas_obj.setFillColor(BRAND_GRAY)
        canvas_obj.setFont("Helvetica", 7)
        canvas_obj.drawRightString(width - 15 * mm, height - 10 * mm, "SALES CLUB INTELLIGENCE")
        canvas_obj.drawString(15 * mm, height - 10 * mm, client.company_name.upper())
        # Footer
        canvas_obj.setStrokeColor(HexColor("#E0E0E0"))
        canvas_obj.setLineWidth(0.5)
        canvas_obj.line(15 * mm, 14 * mm, width - 15 * mm, 14 * mm)
        canvas_obj.setFillColor(BRAND_GRAY)
        canvas_obj.setFont("Helvetica", 7.5)
        canvas_obj.drawString(15 * mm, 8 * mm, f"Confidencial — {client.company_name}")
        canvas_obj.drawRightString(width - 15 * mm, 8 * mm, f"Pág. {doc.page}")
        canvas_obj.drawCentredString(width / 2, 8 * mm, "salesclube.com.br")

    doc = SimpleDocTemplate(
        str(filepath),
        pagesize=A4,
        topMargin=18 * mm,
        bottomMargin=20 * mm,
        leftMargin=15 * mm,
        rightMargin=15 * mm,
        title=report.title,
        author="Sales Club Intelligence",
    )

    doc.build(
        elements,
        onFirstPage=on_first_page,
        onLaterPages=on_later_pages,
    )

    logger.info(f"PDF generated: {filepath}")
    return str(filepath)
