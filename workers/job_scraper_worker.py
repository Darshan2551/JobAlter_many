"""
Main Job Scraper Celery Worker
Orchestrates all platform scrapers, deduplicates jobs,
stores new ones in DB, and triggers the matcher.
"""
import logging
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from workers.celery_app import celery_app
from workers.scrapers.indeed_scraper import scrape_indeed
from workers.scrapers.linkedin_scraper import scrape_linkedin
from workers.scrapers.naukri_scraper import scrape_naukri
from workers.scrapers.wellfound_scraper import scrape_wellfound
from workers.scrapers.foundit_scraper import scrape_foundit
from workers.scrapers.cutshort_scraper import scrape_cutshort
from workers.scrapers.instahyre_scraper import scrape_instahyre

# Use sync SQLAlchemy for Celery tasks
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from app.models import Job
from app.config import settings

logger = logging.getLogger(__name__)

sync_engine = create_engine(settings.SYNC_DATABASE_URL, pool_pre_ping=True)
SyncSession = sessionmaker(bind=sync_engine)


def save_jobs_to_db(jobs_data: list) -> int:
    """
    Insert new jobs, skip duplicates (by source_id).
    Returns count of newly added jobs.
    """
    new_count = 0
    with SyncSession() as session:
        for job_dict in jobs_data:
            source_id = job_dict.get("source_id")
            if source_id:
                existing = session.execute(
                    select(Job).where(Job.source_id == source_id)
                ).scalar_one_or_none()
                if existing:
                    continue

            job = Job(**{k: v for k, v in job_dict.items()
                        if k in Job.__table__.columns.keys()})
            session.add(job)
            new_count += 1

        session.commit()
    return new_count


@celery_app.task(name="workers.job_scraper_worker.scrape_all_platforms", bind=True)
def scrape_all_platforms(self):
    """Main Job Sniper task — runs every 5 minutes."""
    logger.info("🔍 Job Sniper: Starting scrape cycle...")
    all_jobs = []

    scrapers = [
        ("Indeed",     scrape_indeed),
        ("LinkedIn",   scrape_linkedin),
        ("Naukri",     scrape_naukri),
        ("Wellfound",  scrape_wellfound),
        ("Foundit",    scrape_foundit),
        ("Cutshort",   scrape_cutshort),
        ("Instahyre",  scrape_instahyre),
    ]

    for platform_name, scraper_fn in scrapers:
        try:
            jobs = scraper_fn()
            logger.info(f"  ✅ {platform_name}: {len(jobs)} jobs fetched")
            all_jobs.extend(jobs)
        except Exception as e:
            logger.error(f"  ❌ {platform_name} scraper error: {e}")

    total = len(all_jobs)
    logger.info(f"📦 Total scraped: {total} jobs, saving to DB...")

    new_count = save_jobs_to_db(all_jobs)
    logger.info(f"✨ {new_count} new jobs added to DB")

    # Trigger matching for new jobs
    if new_count > 0:
        from workers.job_matcher_worker import match_and_alert_new_jobs
        match_and_alert_new_jobs.delay()

    return {"total_scraped": total, "new_jobs": new_count}
