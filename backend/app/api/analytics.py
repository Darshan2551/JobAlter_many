"""
Analytics API Router — dashboard stats, trends, job pipeline summary.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from datetime import datetime, timedelta

from app.database import get_db
from app.models import Job, Application, TrendingSkill
from app.schemas import StatsOut, TrendingSkillOut
from typing import List

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/stats", response_model=StatsOut)
async def get_stats(db: AsyncSession = Depends(get_db)):
    today = datetime.utcnow().date()

    total_jobs   = (await db.execute(select(func.count(Job.id)))).scalar() or 0
    high_match   = (await db.execute(select(func.count(Job.id)).where(Job.is_high_match == True))).scalar() or 0
    applied      = (await db.execute(select(func.count(Application.id)))).scalar() or 0
    saved        = (await db.execute(select(func.count(Job.id)).where(Job.status == "saved"))).scalar() or 0
    interviews   = (await db.execute(
        select(func.count(Application.id)).where(Application.status == "Interview Scheduled")
    )).scalar() or 0
    jobs_today   = (await db.execute(
        select(func.count(Job.id)).where(
            func.date(Job.scraped_at) == today
        )
    )).scalar() or 0

    return StatsOut(
        total_jobs=total_jobs,
        high_match_jobs=high_match,
        jobs_applied=applied,
        jobs_saved=saved,
        interviews_scheduled=interviews,
        jobs_today=jobs_today,
    )


@router.get("/trends")
async def get_trending_skills(db: AsyncSession = Depends(get_db)):
    """Return trending skills ordered by demand count."""
    result = await db.execute(
        select(TrendingSkill).order_by(TrendingSkill.demand_count.desc()).limit(20)
    )
    skills = result.scalars().all()
    return [TrendingSkillOut.model_validate(s) for s in skills]


@router.get("/timeline")
async def applications_timeline(db: AsyncSession = Depends(get_db)):
    """Applications grouped by date for the last 30 days."""
    since = datetime.utcnow() - timedelta(days=30)
    result = await db.execute(
        select(
            func.date(Application.applied_date).label("date"),
            func.count(Application.id).label("count"),
        )
        .where(Application.applied_date >= since)
        .group_by(func.date(Application.applied_date))
        .order_by(func.date(Application.applied_date))
    )
    rows = result.all()
    return [{"date": str(r[0]), "count": r[1]} for r in rows]


@router.get("/pipeline-summary")
async def pipeline_summary(db: AsyncSession = Depends(get_db)):
    """Count of jobs in each pipeline column."""
    result = await db.execute(
        select(Job.status, func.count(Job.id).label("count")).group_by(Job.status)
    )
    rows = result.all()
    return [{"status": r[0], "count": r[1]} for r in rows]


@router.get("/score-distribution")
async def score_distribution(db: AsyncSession = Depends(get_db)):
    """Histogram of match scores in brackets of 10."""
    result = await db.execute(select(Job.match_score).where(Job.match_score != None))
    scores = [row[0] for row in result.all()]

    buckets = {f"{i*10}-{(i+1)*10}": 0 for i in range(10)}
    for s in scores:
        bucket_idx = min(int(s // 10), 9)
        key = f"{bucket_idx*10}-{(bucket_idx+1)*10}"
        buckets[key] = buckets.get(key, 0) + 1

    return buckets
