"""
Job Matcher + Telegram Alert Celery Worker
After new jobs are saved, this worker:
1. Computes match scores for unscored jobs
2. Sends Telegram alerts for high-match jobs (score > threshold)
"""
import logging
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from workers.celery_app import celery_app
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from app.models import Job, Alert
from app.config import settings
from app.services.job_matcher import compute_match_score

logger = logging.getLogger(__name__)

sync_engine = create_engine(settings.SYNC_DATABASE_URL, pool_pre_ping=True)
SyncSession = sessionmaker(bind=sync_engine)


@celery_app.task(name="workers.job_matcher_worker.match_and_alert_new_jobs", bind=True)
def match_and_alert_new_jobs(self):
    """Score all unmatched jobs and queue Telegram alerts for high matches."""
    with SyncSession() as session:
        # Get jobs without match scores
        unscored = session.execute(
            select(Job).where(Job.match_score == None)
        ).scalars().all()

        logger.info(f"🔎 Scoring {len(unscored)} unscored jobs...")
        high_match_jobs = []

        for job in unscored:
            try:
                result = compute_match_score(
                    job_title=job.title,
                    job_description=job.description or "",
                    job_location=job.location or "",
                    job_skills=job.required_skills or [],
                )
                job.match_score = result["match_score"]
                job.matching_skills = result["matching_skills"]
                job.missing_skills = result["missing_skills"]
                job.is_high_match = result["match_score"] >= settings.HIGH_PRIORITY_THRESHOLD
                job.is_high_priority = result["match_score"] >= settings.HIGH_PRIORITY_THRESHOLD

                if result["match_score"] >= settings.HIGH_MATCH_ALERT_THRESHOLD:
                    high_match_jobs.append(job)

            except Exception as e:
                logger.error(f"Match error for job {job.id}: {e}")

        session.commit()
        logger.info(f"✅ Scored {len(unscored)} jobs. {len(high_match_jobs)} qualify for alerts.")

        for job in high_match_jobs:
            from workers.telegram_alert_worker import send_job_alert
            send_job_alert.delay(str(job.id))

    return {"scored": len(unscored), "alerts_queued": len(high_match_jobs)}
