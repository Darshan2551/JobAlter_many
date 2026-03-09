"""
Telegram Bot — Interactive Commands for AI Job Hunter System
Commands: /start, /jobs, /highmatch, /stats, /applied, /help
"""
import logging
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
from sqlalchemy import create_engine, select, func
from sqlalchemy.orm import sessionmaker
from app.models import Job, Application as AppModel
from app.config import settings
from datetime import datetime, timedelta

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

sync_engine = create_engine(settings.SYNC_DATABASE_URL, pool_pre_ping=True)
SyncSession = sessionmaker(bind=sync_engine)


# ── /start ─────────────────────────────────────────────────────────────────────
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_html(
        "👋 <b>AI Job Hunter Bot</b>\n\n"
        "Hello Darshan! I'm scanning jobs 24/7 and will alert you instantly when "
        "a high-match job appears.\n\n"
        "📋 <b>Commands:</b>\n"
        "/jobs — Latest job matches\n"
        "/highmatch — High match jobs (>75%)\n"
        "/stats — Dashboard stats\n"
        "/applied — Track your applications\n"
        "/help — Show all commands"
    )


# ── /jobs ──────────────────────────────────────────────────────────────────────
async def jobs_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    with SyncSession() as session:
        recent_jobs = session.execute(
            select(Job)
            .where(Job.match_score != None)
            .order_by(Job.match_score.desc())
            .limit(5)
        ).scalars().all()

    if not recent_jobs:
        await update.message.reply_text("🔍 No jobs found yet. The scraper runs every 5 minutes!")
        return

    text = "📋 <b>Latest Jobs Matching Your Profile:</b>\n\n"
    for i, job in enumerate(recent_jobs, 1):
        text += (
            f"{i}. <b>{job.title}</b> — {job.company}\n"
            f"   📍 {job.location or 'N/A'} | 📊 {job.match_score:.0f}% | 🌐 {job.platform}\n"
            f"   🔗 <a href='{job.apply_link}'>Apply →</a>\n\n"
        )
    await update.message.reply_html(text, disable_web_page_preview=True)


# ── /highmatch ─────────────────────────────────────────────────────────────────
async def highmatch_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    with SyncSession() as session:
        jobs = session.execute(
            select(Job)
            .where(Job.match_score >= settings.HIGH_PRIORITY_THRESHOLD)
            .order_by(Job.match_score.desc())
            .limit(8)
        ).scalars().all()

    if not jobs:
        await update.message.reply_text("⭐ No high-match jobs yet. Check back soon!")
        return

    text = f"⭐ <b>High Match Jobs (&gt;{settings.HIGH_PRIORITY_THRESHOLD}%):</b>\n\n"
    for i, job in enumerate(jobs, 1):
        skills_preview = ", ".join((job.matching_skills or [])[:3])
        text += (
            f"{i}. <b>{job.title}</b>\n"
            f"   🏢 {job.company} | 📊 {job.match_score:.0f}%\n"
            f"   ✅ {skills_preview}\n"
            f"   🔗 <a href='{job.apply_link}'>Apply →</a>\n\n"
        )
    await update.message.reply_html(text, disable_web_page_preview=True)


# ── /stats ─────────────────────────────────────────────────────────────────────
async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    today = datetime.utcnow().date()
    with SyncSession() as session:
        total = session.execute(select(func.count(Job.id))).scalar() or 0
        high  = session.execute(select(func.count(Job.id)).where(Job.is_high_match == True)).scalar() or 0
        applied = session.execute(select(func.count(AppModel.id))).scalar() or 0
        saved   = session.execute(select(func.count(Job.id)).where(Job.status == "saved")).scalar() or 0
        interviews = session.execute(select(func.count(AppModel.id)).where(AppModel.status == "Interview Scheduled")).scalar() or 0
        today_jobs = session.execute(select(func.count(Job.id)).where(func.date(Job.scraped_at) == today)).scalar() or 0

    text = (
        "📊 <b>Your Job Hunt Dashboard</b>\n\n"
        f"🔍 Total Jobs Found: <b>{total}</b>\n"
        f"⭐ High Match Jobs: <b>{high}</b>\n"
        f"📨 Applications Sent: <b>{applied}</b>\n"
        f"💾 Jobs Saved: <b>{saved}</b>\n"
        f"🎤 Interviews Scheduled: <b>{interviews}</b>\n"
        f"📅 New Today: <b>{today_jobs}</b>\n\n"
        "🔗 Full Dashboard: http://localhost:3000"
    )
    await update.message.reply_html(text)


# ── /applied ───────────────────────────────────────────────────────────────────
async def applied_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    with SyncSession() as session:
        apps = session.execute(
            select(AppModel, Job)
            .join(Job, AppModel.job_id == Job.id)
            .order_by(AppModel.applied_date.desc())
            .limit(7)
        ).all()

    if not apps:
        await update.message.reply_text("📭 No applications tracked yet. Apply to jobs and track them in the dashboard!")
        return

    text = "📨 <b>Your Recent Applications:</b>\n\n"
    for app, job in apps:
        status_emoji = {"Applied": "📩", "Interview Scheduled": "🎤", "Rejected": "❌", "Offer": "🎉"}.get(app.status, "📩")
        text += (
            f"{status_emoji} <b>{job.title}</b> at {job.company}\n"
            f"   📅 {app.applied_date.strftime('%b %d')} | {app.status}\n\n"
        )
    await update.message.reply_html(text)


# ── /help ──────────────────────────────────────────────────────────────────────
async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_html(
        "🤖 <b>AI Job Hunter Bot — Help</b>\n\n"
        "📋 <b>Available Commands:</b>\n"
        "/jobs — Show latest job matches\n"
        "/highmatch — Show jobs with match score &gt;75%\n"
        "/stats — Dashboard statistics\n"
        "/applied — View tracked applications\n"
        "/help — Show this help message\n\n"
        "🔔 <b>Automatic Alerts:</b>\n"
        "• Instant alert when a job scores &gt;80%\n"
        "• Daily digest every morning at 9:00 AM IST\n\n"
        "🌐 <b>Web Dashboard:</b> http://localhost:3000\n\n"
        "Built with ❤️ for Darshan T"
    )


# ── Main ───────────────────────────────────────────────────────────────────────
def run_bot():
    if not settings.TELEGRAM_BOT_TOKEN:
        logger.error("TELEGRAM_BOT_TOKEN not set. Set it in your .env file.")
        return

    app = Application.builder().token(settings.TELEGRAM_BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("jobs", jobs_command))
    app.add_handler(CommandHandler("highmatch", highmatch_command))
    app.add_handler(CommandHandler("stats", stats_command))
    app.add_handler(CommandHandler("applied", applied_command))
    app.add_handler(CommandHandler("help", help_command))

    logger.info("🤖 Telegram Bot started! Listening for commands...")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    run_bot()
