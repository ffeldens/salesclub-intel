"""PDF Generator for Market Sizing (TAM/SAM/SOM) Reports.

Sales Club branded with funnel visualization, tables, and projections chart.
"""

import logging
from datetime import datetime
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm, cm
from reportlab.lib.colors import HexColor, white, black, Color
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY, TA_RIGHT
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, KeepTogether, HRFlowable, Flowable,
)
from reportlab.pdfgen import canvas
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

# TAM/SAM/SOM colors
TAM_COLOR = HexColor("#AF0002")  # Red
SAM_COLOR = HexColor("#D4534E")  # Lighter red
SOM_COLOR = HexColor("#6AD1D2")  # Teal


class FunnelDiagram(Flowable):
    """Custom flowable that draws a TAM → SAM → SOM funnel."""

    def __init__(self, tam_value, sam_value, som_value, width=160*mm, height=100*mm):
        super().__init__()
        self.tam_value = tam_value
        self.sam_value = sam_value
        self.som_value = som_value
        self.width = width
        self.height = height

    def wrap(self, availWidth, availHeight):
        return self.width, self.height

    def draw(self):
        c = self.canv
        w = self.width
        h = self.height

        # Funnel dimensions
        section_h = h / 3
        margin = 8 * mm

        # TAM (widest)
        tam_w = w - 2 * margin
        tam_x = margin
        tam_y = 2 * section_h
        c.setFillColor(TAM_COLOR)
        c.roundRect(tam_x, tam_y, tam_w, section_h - 4*mm, 3*mm, fill=1, stroke=0)
        c.setFillColor(white)
        c.setFont("Helvetica-Bold", 14)
        c.drawCentredString(w/2, tam_y + section_h/2 + 3*mm, "TAM")
        c.setFont("Helvetica", 11)
        c.drawCentredString(w/2, tam_y + section_h/2 - 8*mm, f"R$ {self.tam_value}")

        # SAM (medium)
        sam_w = tam_w * 0.7
        sam_x = (w - sam_w) / 2
        sam_y = section_h
        c.setFillColor(SAM_COLOR)
        c.roundRect(sam_x, sam_y, sam_w, section_h - 4*mm, 3*mm, fill=1, stroke=0)
        c.setFillColor(white)
        c.setFont("Helvetica-Bold", 14)
        c.drawCentredString(w/2, sam_y + section_h/2 + 3*mm, "SAM")
        c.setFont("Helvetica", 11)
        c.drawCentredString(w/2, sam_y + section_h/2 - 8*mm, f"R$ {self.sam_value}")

        # SOM (narrowest)
        som_w = tam_w * 0.4
        som_x = (w - som_w) / 2
        som_y = 0
        c.setFillColor(SOM_COLOR)
        c.roundRect(som_x, som_y, som_w, section_h - 4*mm, 3*mm, fill=1, stroke=0)
        c.setFillColor(BRAND_BLACK)
        c.setFont("Helvetica-Bold", 14)
        c.drawCentredString(w/2, som_y + section_h/2 + 3*mm, "SOM")
        c.setFont("Helvetica", 11)
        c.drawCentredString(w/2, som_y + section_h/2 - 8*mm, f"R$ {self.som_value}")

        # Arrow connectors
        c.setStrokeColor(BRAND_GRAY)
        c.setLineWidth(1)
        c.setDash(3, 3)
        # TAM → SAM
        c.line(w/2, tam_y, w/2, sam_y + section_h - 4*mm)
        # SAM → SOM
        c.line(w/2, sam_y, w/2, som_y + section_h - 4*mm)
        c.setDash()


def _get_sizing_styles():
    """Create paragraph styles for sizing reports."""
    styles = getSampleStyleSheet()

    styles.add(ParagraphStyle(
        name="SZ_Title", fontName="Helvetica-Bold", fontSize=28,
        leading=34, textColor=BRAND_WHITE, alignment=TA_LEFT, spaceAfter=6*mm,
    ))
    styles.add(ParagraphStyle(
        name="SZ_Subtitle", fontName="Helvetica", fontSize=14,
        leading=18, textColor=BRAND_GRAY, alignment=TA_LEFT, spaceAfter=4*mm,
    ))
    styles.add(ParagraphStyle(
        name="SZ_H1", fontName="Helvetica-Bold", fontSize=22,
        leading=28, textColor=BRAND_RED, spaceBefore=10*mm, spaceAfter=4*mm,
    ))
    styles.add(ParagraphStyle(
        name="SZ_H2", fontName="Helvetica-Bold", fontSize=16,
        leading=20, textColor=BRAND_BLACK, spaceBefore=6*mm, spaceAfter=3*mm,
    ))
    styles.add(ParagraphStyle(
        name="SZ_H3", fontName="Helvetica-Bold", fontSize=13,
        leading=17, textColor=BRAND_WINE, spaceBefore=4*mm, spaceAfter=2*mm,
    ))
    styles.add(ParagraphStyle(
        name="SZ_Body", fontName="Helvetica", fontSize=10.5,
        leading=15, textColor=HexColor("#333333"), alignment=TA_JUSTIFY, spaceAfter=3*mm,
    ))
    styles.add(ParagraphStyle(
        name="SZ_BodyWhite", fontName="Helvetica", fontSize=10.5,
        leading=15, textColor=BRAND_WHITE, alignment=TA_JUSTIFY, spaceAfter=3*mm,
    ))
    styles.add(ParagraphStyle(
        name="SZ_Bullet", fontName="Helvetica", fontSize=10.5,
        leading=14, textColor=HexColor("#333333"), leftIndent=10*mm,
        bulletIndent=4*mm, spaceBefore=1.5*mm, spaceAfter=1.5*mm,
    ))
    styles.add(ParagraphStyle(
        name="SZ_Source", fontName="Helvetica", fontSize=8.5,
        leading=11, textColor=BRAND_GRAY, leftIndent=10*mm, spaceAfter=1*mm,
    ))
    styles.add(ParagraphStyle(
        name="SZ_Footer", fontName="Helvetica", fontSize=8,
        leading=10, textColor=BRAND_GRAY, alignment=TA_CENTER,
    ))
    styles.add(ParagraphStyle(
        name="SZ_BigNumber", fontName="Helvetica-Bold", fontSize=20,
        leading=24, textColor=BRAND_RED, alignment=TA_CENTER, spaceAfter=2*mm,
    ))
    styles.add(ParagraphStyle(
        name="SZ_Label", fontName="Helvetica", fontSize=9,
        leading=12, textColor=BRAND_GRAY, alignment=TA_CENTER, spaceAfter=1*mm,
    ))

    return styles


def _format_brl(value):
    """Format a number as BRL billions string."""
    try:
        v = float(value)
        if v >= 1:
            return f"{v:.1f} bi"
        else:
            return f"{v * 1000:.0f} mi"
    except (ValueError, TypeError):
        return str(value)


def generate_sizing_pdf(report, client, data: dict, db) -> str:
    """Generate a branded Market Sizing PDF report."""
    storage_dir = Path(settings.reports_storage_path) / str(client.id)
    storage_dir.mkdir(parents=True, exist_ok=True)

    filename = f"sizing_{client.company_name.replace(' ', '_')}_{datetime.utcnow().strftime('%Y-%m')}.pdf"
    filepath = storage_dir / filename

    styles = _get_sizing_styles()
    elements = []

    # ── COVER PAGE ─────────────────────────────────────────────
    elements.append(Spacer(1, 60*mm))
    elements.append(Paragraph("SALES CLUB", styles["SZ_Title"]))
    elements.append(Paragraph("MARKET SIZING", styles["SZ_Title"]))
    elements.append(Spacer(1, 10*mm))

    elements.append(HRFlowable(
        width="40%", thickness=2, color=BRAND_RED,
        spaceBefore=2*mm, spaceAfter=6*mm,
    ))

    elements.append(Paragraph("Dimensionamento de Mercado — TAM / SAM / SOM", styles["SZ_Subtitle"]))
    elements.append(Paragraph(
        f"<b>{client.company_name}</b> — {client.market_scope}",
        ParagraphStyle(name="cover_market_sz", fontName="Helvetica-Bold", fontSize=16,
                       leading=20, textColor=BRAND_RED, spaceAfter=8*mm),
    ))
    elements.append(Paragraph(
        f"Gerado em: {datetime.utcnow().strftime('%d/%m/%Y às %H:%M UTC')}",
        styles["SZ_Subtitle"],
    ))

    elements.append(PageBreak())

    # ── TABLE OF CONTENTS ──────────────────────────────────────
    elements.append(Paragraph("Índice", styles["SZ_H1"]))
    elements.append(Spacer(1, 4*mm))
    toc_items = [
        "1. Sumário Executivo",
        "2. Visão Geral TAM / SAM / SOM",
        "3. TAM — Total Addressable Market",
        "4. SAM — Serviceable Addressable Market",
        "5. SOM — Serviceable Obtainable Market",
        "6. Dinâmica de Mercado",
        "7. Landscape Competitivo",
        "8. Projeções (1, 3 e 5 anos)",
        "9. Recomendações Estratégicas",
    ]
    for item in toc_items:
        elements.append(Paragraph(item, styles["SZ_Body"]))
    elements.append(PageBreak())

    # ── EXECUTIVE SUMMARY ──────────────────────────────────────
    elements.append(Paragraph("Sumário Executivo", styles["SZ_H1"]))
    elements.append(HRFlowable(width="100%", thickness=1, color=BRAND_RED,
                               spaceBefore=1*mm, spaceAfter=4*mm))

    # Info box
    tam_data = data.get("tam", {})
    sam_data = data.get("sam", {})
    som_data = data.get("som", {})

    info_data = [
        ["Mercado Avaliado", client.market_scope],
        ["Empresa", client.company_name],
        ["TAM Estimado", f"R$ {_format_brl(tam_data.get('value_brl_billions', 'N/D'))}"],
        ["SAM Estimado", f"R$ {_format_brl(sam_data.get('value_brl_billions', 'N/D'))}"],
        ["SOM Estimado", f"R$ {_format_brl(som_data.get('value_brl_billions', 'N/D'))}"],
    ]
    info_table = Table(info_data, colWidths=[45*mm, 120*mm])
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
    elements.append(Spacer(1, 6*mm))

    summary_text = data.get("executive_summary", "Sumário não disponível.")
    for paragraph in summary_text.split("\n\n"):
        if paragraph.strip():
            elements.append(Paragraph(paragraph.strip(), styles["SZ_Body"]))

    elements.append(PageBreak())

    # ── FUNNEL VISUALIZATION ────────────────────────────────────
    elements.append(Paragraph("Visão Geral TAM / SAM / SOM", styles["SZ_H1"]))
    elements.append(HRFlowable(width="100%", thickness=1.5, color=BRAND_RED,
                               spaceBefore=1*mm, spaceAfter=6*mm))

    tam_formatted = _format_brl(tam_data.get("value_brl_billions", 0))
    sam_formatted = _format_brl(sam_data.get("value_brl_billions", 0))
    som_formatted = _format_brl(som_data.get("value_brl_billions", 0))

    funnel = FunnelDiagram(tam_formatted, sam_formatted, som_formatted)
    elements.append(funnel)
    elements.append(Spacer(1, 6*mm))

    # Legend
    legend_data = [
        [Paragraph("<b>TAM</b> — Total Addressable Market", styles["SZ_Body"]),
         Paragraph(f"R$ {tam_formatted}", ParagraphStyle(name="tam_val", fontName="Helvetica-Bold",
                                                          fontSize=12, textColor=TAM_COLOR, alignment=TA_RIGHT))],
        [Paragraph("<b>SAM</b> — Serviceable Addressable Market", styles["SZ_Body"]),
         Paragraph(f"R$ {sam_formatted}", ParagraphStyle(name="sam_val", fontName="Helvetica-Bold",
                                                          fontSize=12, textColor=SAM_COLOR, alignment=TA_RIGHT))],
        [Paragraph("<b>SOM</b> — Serviceable Obtainable Market", styles["SZ_Body"]),
         Paragraph(f"R$ {som_formatted}", ParagraphStyle(name="som_val", fontName="Helvetica-Bold",
                                                          fontSize=12, textColor=SOM_COLOR, alignment=TA_RIGHT))],
    ]
    legend_table = Table(legend_data, colWidths=[120*mm, 45*mm])
    legend_table.setStyle(TableStyle([
        ("PADDING", (0, 0), (-1, -1), 4),
        ("LINEBELOW", (0, 0), (-1, -2), 0.5, HexColor("#E0E0E0")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    elements.append(legend_table)

    elements.append(PageBreak())

    # ── TAM DETAIL ──────────────────────────────────────────────
    for section_key, section_label, section_color in [
        ("tam", "TAM — Total Addressable Market", TAM_COLOR),
        ("sam", "SAM — Serviceable Addressable Market", SAM_COLOR),
        ("som", "SOM — Serviceable Obtainable Market", SOM_COLOR),
    ]:
        section = data.get(section_key, {})
        if not section:
            continue

        elements.append(Paragraph(section_label, styles["SZ_H1"]))
        elements.append(HRFlowable(width="100%", thickness=1.5, color=section_color,
                                   spaceBefore=1*mm, spaceAfter=4*mm))

        # Description
        elements.append(Paragraph(section.get("description", ""), styles["SZ_Body"]))

        # Values table
        val_data = [
            ["Valor (BRL)", f"R$ {_format_brl(section.get('value_brl_billions', 'N/D'))}"],
            ["Valor (USD)", f"US$ {_format_brl(section.get('value_usd_billions', 'N/D'))}"],
            ["Crescimento anual", f"{section.get('growth_rate_percent', 'N/D')}%"],
        ]
        val_table = Table(val_data, colWidths=[50*mm, 115*mm])
        val_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), HexColor("#F5F5F5")),
            ("TEXTCOLOR", (0, 0), (0, -1), section_color),
            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
            ("FONTNAME", (1, 0), (1, -1), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 10),
            ("PADDING", (0, 0), (-1, -1), 6),
            ("GRID", (0, 0), (-1, -1), 0.5, HexColor("#E0E0E0")),
        ]))
        elements.append(val_table)
        elements.append(Spacer(1, 4*mm))

        # Methodology
        elements.append(Paragraph("<b>Metodologia:</b>", styles["SZ_H3"]))
        elements.append(Paragraph(section.get("methodology", ""), styles["SZ_Body"]))

        # Key assumptions or filters
        assumptions = section.get("key_assumptions") or section.get("filters_applied") or []
        if assumptions:
            label = "Premissas:" if "key_assumptions" in section else "Filtros aplicados:"
            elements.append(Paragraph(f"<b>{label}</b>", styles["SZ_H3"]))
            for item in assumptions:
                elements.append(Paragraph(f"<bullet>&bull;</bullet> {item}", styles["SZ_Bullet"]))

        # Capture strategy (SOM only)
        if section_key == "som" and section.get("capture_strategy"):
            elements.append(Paragraph("<b>Estratégia de captura:</b>", styles["SZ_H3"]))
            elements.append(Paragraph(section["capture_strategy"], styles["SZ_Body"]))

        # Sources
        sources = section.get("sources", [])
        if sources:
            elements.append(Spacer(1, 2*mm))
            elements.append(Paragraph("<i>Fontes:</i>", styles["SZ_Source"]))
            for src in sources:
                elements.append(Paragraph(f"  — {src}", styles["SZ_Source"]))

        elements.append(PageBreak())

    # ── MARKET DYNAMICS ─────────────────────────────────────────
    dynamics = data.get("market_dynamics", {})
    if dynamics:
        elements.append(Paragraph("Dinâmica de Mercado", styles["SZ_H1"]))
        elements.append(HRFlowable(width="100%", thickness=1.5, color=BRAND_RED,
                                   spaceBefore=1*mm, spaceAfter=4*mm))

        # Drivers
        elements.append(Paragraph("🟢 Fatores de Crescimento (Drivers)", styles["SZ_H2"]))
        for driver in dynamics.get("drivers", []):
            elements.append(Paragraph(f"<bullet>&bull;</bullet> {driver}", styles["SZ_Bullet"]))

        elements.append(Spacer(1, 4*mm))

        # Barriers
        elements.append(Paragraph("🔴 Barreiras", styles["SZ_H2"]))
        for barrier in dynamics.get("barriers", []):
            elements.append(Paragraph(f"<bullet>&bull;</bullet> {barrier}", styles["SZ_Bullet"]))

        elements.append(Spacer(1, 4*mm))

        # Trends
        elements.append(Paragraph("📈 Tendências", styles["SZ_H2"]))
        for trend in dynamics.get("trends", []):
            elements.append(Paragraph(f"<bullet>&bull;</bullet> {trend}", styles["SZ_Bullet"]))

        elements.append(PageBreak())

    # ── COMPETITIVE LANDSCAPE ───────────────────────────────────
    landscape = data.get("competitive_landscape", {})
    if landscape:
        elements.append(Paragraph("Landscape Competitivo", styles["SZ_H1"]))
        elements.append(HRFlowable(width="100%", thickness=1.5, color=BRAND_RED,
                                   spaceBefore=1*mm, spaceAfter=4*mm))

        # Overview
        overview_data = [
            ["Players estimados", str(landscape.get("total_players_estimate", "N/D"))],
            ["Concentração", str(landscape.get("market_concentration", "N/D"))],
        ]
        ov_table = Table(overview_data, colWidths=[50*mm, 115*mm])
        ov_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), HexColor("#F5F5F5")),
            ("TEXTCOLOR", (0, 0), (0, -1), BRAND_RED),
            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 10),
            ("PADDING", (0, 0), (-1, -1), 6),
            ("GRID", (0, 0), (-1, -1), 0.5, HexColor("#E0E0E0")),
        ]))
        elements.append(ov_table)
        elements.append(Spacer(1, 4*mm))

        # Top players table
        top_players = landscape.get("top_players", [])
        if top_players:
            elements.append(Paragraph("Principais Players", styles["SZ_H2"]))
            player_header = [
                Paragraph("<b>Empresa</b>", styles["SZ_Body"]),
                Paragraph("<b>Market Share Est.</b>", styles["SZ_Body"]),
                Paragraph("<b>Posicionamento</b>", styles["SZ_Body"]),
            ]
            player_rows = [player_header]
            for p in top_players:
                player_rows.append([
                    Paragraph(str(p.get("name", "")), styles["SZ_Body"]),
                    Paragraph(f"{p.get('estimated_share_percent', 'N/D')}%", styles["SZ_Body"]),
                    Paragraph(str(p.get("positioning", "")), styles["SZ_Body"]),
                ])

            player_table = Table(player_rows, colWidths=[45*mm, 35*mm, 85*mm])
            player_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), HexColor("#F5F5F5")),
                ("TEXTCOLOR", (0, 0), (-1, 0), BRAND_RED),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("PADDING", (0, 0), (-1, -1), 5),
                ("GRID", (0, 0), (-1, -1), 0.5, HexColor("#E0E0E0")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]))
            elements.append(player_table)

        elements.append(PageBreak())

    # ── PROJECTIONS ─────────────────────────────────────────────
    projections = data.get("projections", {})
    if projections:
        elements.append(Paragraph("Projeções (1, 3 e 5 anos)", styles["SZ_H1"]))
        elements.append(HRFlowable(width="100%", thickness=1.5, color=BRAND_RED,
                                   spaceBefore=1*mm, spaceAfter=4*mm))

        cagr = projections.get("cagr_percent", "N/D")
        elements.append(Paragraph(f"<b>CAGR estimado: {cagr}%</b>", styles["SZ_H3"]))
        elements.append(Spacer(1, 4*mm))

        # Projections table
        proj_header = ["", "Ano 1", "Ano 3", "Ano 5"]
        y1 = projections.get("year_1", {})
        y3 = projections.get("year_3", {})
        y5 = projections.get("year_5", {})

        proj_rows = [
            proj_header,
            ["TAM",
             f"R$ {_format_brl(y1.get('tam_brl_billions', 'N/D'))}",
             f"R$ {_format_brl(y3.get('tam_brl_billions', 'N/D'))}",
             f"R$ {_format_brl(y5.get('tam_brl_billions', 'N/D'))}"],
            ["SAM",
             f"R$ {_format_brl(y1.get('sam_brl_billions', 'N/D'))}",
             f"R$ {_format_brl(y3.get('sam_brl_billions', 'N/D'))}",
             f"R$ {_format_brl(y5.get('sam_brl_billions', 'N/D'))}"],
            ["SOM",
             f"R$ {_format_brl(y1.get('som_brl_billions', 'N/D'))}",
             f"R$ {_format_brl(y3.get('som_brl_billions', 'N/D'))}",
             f"R$ {_format_brl(y5.get('som_brl_billions', 'N/D'))}"],
        ]

        proj_table = Table(proj_rows, colWidths=[30*mm, 43*mm, 43*mm, 43*mm])
        proj_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), BRAND_RED),
            ("TEXTCOLOR", (0, 0), (-1, 0), white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("BACKGROUND", (0, 1), (0, -1), HexColor("#F5F5F5")),
            ("FONTNAME", (0, 1), (0, -1), "Helvetica-Bold"),
            ("TEXTCOLOR", (0, 1), (0, 1), TAM_COLOR),
            ("TEXTCOLOR", (0, 2), (0, 2), SAM_COLOR),
            ("TEXTCOLOR", (0, 3), (0, 3), SOM_COLOR),
            ("FONTSIZE", (0, 0), (-1, -1), 10),
            ("PADDING", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.5, HexColor("#E0E0E0")),
            ("ALIGN", (1, 0), (-1, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ]))
        elements.append(proj_table)

        elements.append(PageBreak())

    # ── RECOMMENDATIONS ─────────────────────────────────────────
    recommendations = data.get("recommendations", [])
    if recommendations:
        elements.append(Paragraph("Recomendações Estratégicas", styles["SZ_H1"]))
        elements.append(HRFlowable(width="100%", thickness=1.5, color=BRAND_RED,
                                   spaceBefore=1*mm, spaceAfter=4*mm))

        for i, rec in enumerate(recommendations, 1):
            elements.append(Paragraph(
                f"<b>{i}.</b> {rec}", styles["SZ_Body"]
            ))
            elements.append(Spacer(1, 2*mm))

    # ── DISCLAIMER ──────────────────────────────────────────────
    elements.append(Spacer(1, 20*mm))
    elements.append(HRFlowable(width="60%", thickness=1, color=BRAND_GRAY,
                               spaceBefore=4*mm, spaceAfter=4*mm))
    elements.append(Paragraph(
        "Este relatório de dimensionamento de mercado foi gerado combinando dados públicos "
        "(IBGE, Banco Central) com síntese por inteligência artificial. Os valores são estimativas "
        "e devem ser validados com pesquisas de mercado específicas antes de decisões de investimento. "
        "Distribuição restrita aos destinatários autorizados.",
        ParagraphStyle(name="disclaimer_sz", fontName="Helvetica", fontSize=8,
                       leading=11, textColor=BRAND_GRAY, alignment=TA_CENTER),
    ))
    elements.append(Spacer(1, 4*mm))
    elements.append(Paragraph(
        f"© {datetime.utcnow().year} Sales Club Intelligence — salesclube.com.br",
        styles["SZ_Footer"],
    ))

    # ── BUILD PDF ──────────────────────────────────────────────
    def on_first_page(canvas_obj, doc):
        """Dark cover page."""
        width, height = A4
        canvas_obj.setFillColor(BRAND_BLACK)
        canvas_obj.rect(0, 0, width, height, fill=1, stroke=0)
        canvas_obj.setFillColor(BRAND_RED)
        canvas_obj.rect(0, height - 6*mm, width, 6*mm, fill=1, stroke=0)
        canvas_obj.setFillColor(BRAND_GRAY)
        canvas_obj.setFont("Helvetica", 9)
        canvas_obj.drawCentredString(width / 2, 15*mm, "salesclube.com.br")

    def on_later_pages(canvas_obj, doc):
        """Header and footer for content pages."""
        width, height = A4
        canvas_obj.setFillColor(BRAND_RED)
        canvas_obj.rect(0, height - 3*mm, width, 3*mm, fill=1, stroke=0)
        canvas_obj.setFillColor(BRAND_GRAY)
        canvas_obj.setFont("Helvetica", 7)
        canvas_obj.drawRightString(width - 15*mm, height - 10*mm, "SALES CLUB — MARKET SIZING")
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
        str(filepath),
        pagesize=A4,
        topMargin=18*mm,
        bottomMargin=20*mm,
        leftMargin=15*mm,
        rightMargin=15*mm,
        title=report.title,
        author="Sales Club Intelligence",
    )

    doc.build(elements, onFirstPage=on_first_page, onLaterPages=on_later_pages)

    logger.info(f"Sizing PDF generated: {filepath}")
    return str(filepath)
