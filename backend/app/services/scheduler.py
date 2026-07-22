"""APScheduler — scheduled report generation based on client frequency."""

import logging
from datetime import datetime
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.models.models import Client, FrequencyEnum
from app.services.report_generator import ReportGeneratorService

logger = logging.getLogger(__name__)

scheduler = BackgroundScheduler()


def check_and_generate_reports():
    """
    Check all active clients and generate reports when due.
    Runs daily at 06:00 UTC.
    """
    logger.info("Scheduler: checking for due reports...")
    db: Session = SessionLocal()
    try:
        now = datetime.utcnow()
        clients = db.query(Client).filter(
            Client.is_active == True,
            Client.next_report_date <= now,
        ).all()

        if not clients:
            logger.info("Scheduler: no reports due today")
            return

        for client in clients:
            logger.info(f"Scheduler: generating report for {client.company_name}")
            try:
                service = ReportGeneratorService(db)
                report = service.create_pending_report(client)
                db.commit()

                # Generate and send
                service.generate_and_deliver(report_id=report.id, send_email=True)

                # Update next report date
                from app.api.client_routes import _compute_next_report_date
                freq_val = client.frequency.value if isinstance(client.frequency, FrequencyEnum) else client.frequency
                client.next_report_date = _compute_next_report_date(freq_val)
                db.commit()

                logger.info(f"Scheduler: report for {client.company_name} queued successfully")

            except Exception as e:
                logger.error(f"Scheduler: failed for {client.company_name}: {e}")
                continue

    except Exception as e:
        logger.error(f"Scheduler error: {e}", exc_info=True)
    finally:
        db.close()


def start_scheduler():
    """Initialize and start the background scheduler."""
    # Run daily at 06:00 UTC (03:00 BRT)
    scheduler.add_job(
        check_and_generate_reports,
        trigger=CronTrigger(hour=6, minute=0),
        id="daily_report_check",
        name="Check and generate due reports",
        replace_existing=True,
    )
    scheduler.start()
    logger.info("Scheduler started — checking for due reports daily at 06:00 UTC")


def stop_scheduler():
    """Gracefully shutdown the scheduler."""
    if scheduler.running:
        scheduler.shutdown(wait=False)
        logger.info("Scheduler stopped")
