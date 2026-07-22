"""Email service — sends branded report emails via SMTP."""

import logging
import asyncio
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from pathlib import Path
from aiosmtplib import send as aiosmtp_send
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


def _build_html_email(report, client_name: str) -> str:
    """Build Sales Club branded HTML email body."""
    period = f"{report.analysis_period_start.strftime('%d/%m/%Y')} a {report.analysis_period_end.strftime('%d/%m/%Y')}"

    return f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <style>
    body {{
      font-family: 'Heebo', 'Helvetica Neue', Arial, sans-serif;
      background-color: #0C0C0C;
      color: #FAFAFA;
      margin: 0;
      padding: 0;
    }}
    .container {{
      max-width: 600px;
      margin: 0 auto;
      background-color: #121316;
      border-radius: 8px;
      overflow: hidden;
    }}
    .header {{
      background-color: #AF0002;
      padding: 24px 32px;
      text-align: center;
    }}
    .header h1 {{
      color: #FFFFFF;
      font-size: 22px;
      margin: 0;
      font-weight: 700;
      letter-spacing: 2px;
    }}
    .header p {{
      color: rgba(255,255,255,0.8);
      font-size: 12px;
      margin: 8px 0 0 0;
      letter-spacing: 1px;
    }}
    .body {{
      padding: 32px;
    }}
    .body h2 {{
      color: #AF0002;
      font-size: 18px;
      margin: 0 0 8px 0;
    }}
    .body p {{
      color: #FAFAFA;
      font-size: 14px;
      line-height: 1.6;
      margin: 0 0 16px 0;
    }}
    .info-box {{
      background-color: #1F2124;
      border-left: 3px solid #AF0002;
      padding: 16px;
      margin: 16px 0;
      border-radius: 0 8px 8px 0;
    }}
    .info-box span {{
      display: block;
      color: #54595F;
      font-size: 11px;
      text-transform: uppercase;
      letter-spacing: 1px;
      margin-bottom: 4px;
    }}
    .info-box strong {{
      color: #FAFAFA;
      font-size: 14px;
    }}
    .cta {{
      display: inline-block;
      background-color: #AF0002;
      color: #FFFFFF !important;
      text-decoration: none;
      padding: 12px 32px;
      border-radius: 12px;
      font-weight: 600;
      font-size: 14px;
      text-transform: uppercase;
      letter-spacing: 1px;
      margin-top: 16px;
    }}
    .footer {{
      padding: 20px 32px;
      text-align: center;
      border-top: 1px solid rgba(237,237,237,0.08);
    }}
    .footer p {{
      color: #54595F;
      font-size: 11px;
      margin: 0;
      line-height: 1.5;
    }}
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <h1>SALES CLUB INTELLIGENCE</h1>
      <p>RELATÓRIO DE INTELIGÊNCIA COMPETITIVA</p>
    </div>
    <div class="body">
      <h2>Novo relatório disponível</h2>
      <p>Olá,</p>
      <p>
        Seu relatório de inteligência competitiva estratégica para
        <strong>{client_name}</strong> está pronto.
      </p>
      <div class="info-box">
        <span>Mercado</span>
        <strong>{report.market_evaluated}</strong>
      </div>
      <div class="info-box">
        <span>Período de Análise</span>
        <strong>{period}</strong>
      </div>
      <p>
        O relatório completo em PDF está anexo a este e-mail. Ele inclui
        análises econômicas, movimentos de concorrentes, tendências tecnológicas,
        fatores climáticos, cenário geopolítico, tendências demográficas,
        revisão de oportunidades e ameaças, e as principais notícias do mercado.
      </p>
      <p style="color: #54595F; font-size: 12px; font-style: italic;">
        Este relatório é confidencial e destinado exclusivamente aos
        destinatários autorizados.
      </p>
    </div>
    <div class="footer">
      <p>
        Sales Club Intelligence<br>
        salesclube.com.br
      </p>
    </div>
  </div>
</body>
</html>"""


def send_report_email(report, recipients: list):
    """
    Send report PDF as email attachment to all recipients.

    Args:
        report: Report model instance (must have pdf_path and client loaded)
        recipients: List of Recipient model instances
    """
    if not report.pdf_path or not Path(report.pdf_path).exists():
        raise FileNotFoundError(f"PDF not found: {report.pdf_path}")

    client_name = report.client.company_name
    subject = f"📊 Relatório de Inteligência — {client_name} | {report.analysis_period_end.strftime('%b/%Y')}"
    html_body = _build_html_email(report, client_name)

    # Read PDF attachment
    pdf_path = Path(report.pdf_path)

    for recipient in recipients:
        try:
            msg = MIMEMultipart("mixed")
            msg["From"] = f"{settings.email_from_name} <{settings.email_from_address}>"
            msg["To"] = f"{recipient.name} <{recipient.email}>"
            msg["Subject"] = subject

            # HTML body
            html_part = MIMEText(html_body, "html", "utf-8")
            msg.attach(html_part)

            # PDF attachment
            with open(pdf_path, "rb") as f:
                pdf_attachment = MIMEBase("application", "pdf")
                pdf_attachment.set_payload(f.read())
                encoders.encode_base64(pdf_attachment)
                pdf_attachment.add_header(
                    "Content-Disposition",
                    f"attachment; filename={pdf_path.name}",
                )
                msg.attach(pdf_attachment)

            # Send via asyncio
            loop = asyncio.new_event_loop()
            loop.run_until_complete(
                aiosmtp_send(
                    msg,
                    hostname=settings.smtp_host,
                    port=settings.smtp_port,
                    username=settings.smtp_user,
                    password=settings.smtp_password,
                    start_tls=True,
                )
            )
            loop.close()

            logger.info(f"Email sent to {recipient.email} ({recipient.name})")

        except Exception as e:
            logger.error(f"Failed to send email to {recipient.email}: {e}")
            raise
