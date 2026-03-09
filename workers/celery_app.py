"""
Celery Application Configuration
Broker: Redis   Backend: Redis
Beat schedule: job scraper every 5 min, daily digest at 09:00 IST (03:30 UTC)
"""
import os
from celery import Celery
from celery.schedules import crontab

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

celery_app = Celery(
    "ai_job_hunter",
    broker=REDIS_URL,
    backend=REDIS_URL,
    include=[
        "workers.job_scraper_worker",
        "workers.job_matcher_worker",
        "workers.telegram_alert_worker",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Kolkata",
    enable_utc=True,
    task_track_started=True,
    broker_connection_retry_on_startup=True,
)

# ── Beat (periodic tasks) ─────────────────────────────────────────────────────
celery_app.conf.beat_schedule = {
    # Job Sniper: scan every 5 minutes
    "scrape-all-platforms": {
        "task": "workers.job_scraper_worker.scrape_all_platforms",
        "schedule": int(os.getenv("SCRAPE_INTERVAL_SECONDS", 300)),
    },
    # Daily digest at 09:00 IST = 03:30 UTC
    "daily-digest": {
        "task": "workers.telegram_alert_worker.send_daily_digest",
        "schedule": crontab(hour=3, minute=30),
    },
}

if __name__ == "__main__":
    celery_app.start()
