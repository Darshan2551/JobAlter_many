"""
Telegram Alert Celery Worker
- Sends instant job match alerts (score > 80%)
- Sends daily digest at 09:00 IST
"""
import logging
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

import requests
from workers.celery_app import celery_app
from sqlalchemy import create_engine, select, func
from sqlalchemy.orm import sessionmaker
from app.models import Job, Application, Alert
from app.config import settings
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

sync_engine = create_engine(settings.SYNC_DATABASE_URL, pool_pre_ping=True)
SyncSession = sessionmaker(bind=sync_engine)


def send_telegram_message(text: str, parse_mode: str = "HTML") -> bool:
    """Send a message to configured Telegram chat."""
    if not settings.TELEGRAM_BOT_TOKEN or not settings.TELEGRAM_CHAT_ID:
        logger.warning("Telegram credentials not configured.")
        return False

    url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": settings.TELEGRAM_CHAT_ID,
        "text": text,
        "parse_mode": parse_mode,
        "disable_web_page_preview": False,
    }
    try:
        resp = requests.post(url, json=payload, timeout=15)
        resp.raise_for_status()
        return True
    except Exception as e:
        logger.error(f"Telegram send error: {e}")
        return False


def format_job_alert(job: Job) -> str:
    skills_matched = ", ".join(job.matching_skills[:5]) if job.matching_skills else "N/A"
    skills_missing = ", ".join(job.missing_skills[:4]) if job.missing_skills else "None 🎉"
    salary_info = f"\n💰 <b>Salary:</b> {job.salary}" if job.salary else ""
    exp_info = f"\n📋 <b>Experience:</b> {job.experience_required}" if job.experience_required else ""

    return f"""🚀 <b>New High Match Job Found!</b>

🎯 <b>Role:</b> {job.title}
🏢 <b>Company:</b> {job.company}
🌐 <b>Platform:</b> {job.platform}
📍 <b>Location:</b> {job.location or 'Not specified'}{salary_info}{exp_info}
📊 <b>Match Score:</b> {job.match_score:.0f}%

✅ <b>Matching Skills:</b>
{skills_matched}

❌ <b>Missing Skills:</b>
{skills_missing}

🔗 <b>Apply Here:</b>
<a href="{job.apply_link}">Click to Apply →</a>

⏰ Apply early — first applicants get priority!"""


@celery_app.task(name="workers.telegram_alert_worker.send_job_alert", bind=True)
def send_job_alert(self, job_id: str):
    """Send a Telegram alert for a specific high-match job."""
    import uuid
    with SyncSession() as session:
        job = session.execute(
            select(Job).where(Job.id == uuid.UUID(job_id))
        ).scalar_one_or_none()

        if not job:
            logger.error(f"Job {job_id} not found for alert")
            return

        message = format_job_alert(job)
        success = send_telegram_message(message)

        # Log alert in DB
        alert = Alert(
            job_id=job.id,
            alert_type="new_match",
            message=message,
            is_sent=success,
            sent_at=datetime.utcnow() if success else None,
        )
        session.add(alert)
        session.commit()

        logger.info(f"{'✅' if success else '❌'} Alert sent for: {job.title} @ {job.company}")
    return {"sent": success, "job_id": job_id}


@celery_app.task(name="workers.telegram_alert_worker.send_daily_digest", bind=True)
def send_daily_digest(self):
    """Send the morning daily digest summary."""
    today = datetime.utcnow().date()
    yesterday = today - timedelta(days=1)

    with SyncSession() as session:
        total_new = session.execute(
            select(func.count(Job.id)).where(func.date(Job.scraped_at) == today)
        ).scalar() or 0

        high_match = session.execute(
            select(func.count(Job.id)).where(
                Job.is_high_match == True,
                func.date(Job.scraped_at) == today,
            )
        ).scalar() or 0

        saved = session.execute(
            select(func.count(Job.id)).where(Job.status == "saved")
        ).scalar() or 0

        apps_yesterday = session.execute(
            select(func.count(Application.id)).where(
                func.date(Application.applied_date) == yesterday
            )
        ).scalar() or 0

        # Get top 5 high match jobs of the day
        top_jobs = session.execute(
            select(Job)
            .where(Job.is_high_match == True, func.date(Job.scraped_at) == today)
            .order_by(Job.match_score.desc())
            .limit(5)
        ).scalars().all()

    top_jobs_text = ""
    for i, job in enumerate(top_jobs, 1):
        top_jobs_text += f"\n{i}. {job.title} — {job.company} ({job.match_score:.0f}%)"

    message = f"""☀️ <b>Good Morning, Darshan! Daily Job Digest</b>

📅 <b>{today.strftime('%B %d, %Y')}</b>

📊 <b>Today's Summary:</b>
🔍 New Jobs Found: <b>{total_new}</b>
⭐ High Match Jobs: <b>{high_match}</b>
💾 Saved Jobs: <b>{saved}</b>
📨 Applications Yesterday: <b>{apps_yesterday}</b>

🏆 <b>Top High-Match Jobs Today:</b>{top_jobs_text if top_jobs_text else chr(10) + "No high-match jobs yet today."}

💡 <b>Today's Strategy:</b>
✅ Apply to 10 high-match jobs
📩 Message 5 recruiters on LinkedIn
💻 Push 1 GitHub commit
🔗 Open Dashboard: http://localhost:3000

Good luck! 🚀"""

    success = send_telegram_message(message)
    logger.info(f"Daily digest sent: {success}")

    with SyncSession() as session:
        alert = Alert(
            alert_type="daily_digest",
            message=message,
            is_sent=success,
            sent_at=datetime.utcnow() if success else None,
        )
        session.add(alert)
        session.commit()

    return {"sent": success}
