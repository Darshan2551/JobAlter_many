"""
Jobs API Router — CRUD + filtering + pipeline management.
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, func, and_, or_
from typing import List, Optional
import uuid

from app.database import get_db
from app.models import Job
from app.schemas import JobOut, JobCreate, JobStatusUpdate
from app.services.job_matcher import compute_match_score
from app.config import settings

router = APIRouter(prefix="/api/jobs", tags=["jobs"])


@router.get("", response_model=List[JobOut])
async def list_jobs(
    platform: Optional[str] = None,
    status: Optional[str] = None,
    min_score: Optional[float] = None,
    search: Optional[str] = None,
    limit: int = Query(50, le=200),
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
):
    """List jobs with optional filters."""
    stmt = select(Job).order_by(Job.scraped_at.desc())

    if platform:
        stmt = stmt.where(Job.platform.ilike(f"%{platform}%"))
    if status:
        stmt = stmt.where(Job.status == status)
    if min_score is not None:
        stmt = stmt.where(Job.match_score >= min_score)
    if search:
        stmt = stmt.where(
            or_(
                Job.title.ilike(f"%{search}%"),
                Job.company.ilike(f"%{search}%"),
                Job.description.ilike(f"%{search}%"),
            )
        )

    stmt = stmt.limit(limit).offset(offset)
    result = await db.execute(stmt)
    return result.scalars().all()


@router.get("/high-match", response_model=List[JobOut])
async def get_high_match_jobs(
    limit: int = 20,
    db: AsyncSession = Depends(get_db),
):
    """Return jobs with match score above the high-priority threshold."""
    stmt = (
        select(Job)
        .where(Job.match_score >= settings.HIGH_PRIORITY_THRESHOLD)
        .order_by(Job.match_score.desc())
        .limit(limit)
    )
    result = await db.execute(stmt)
    return result.scalars().all()


@router.get("/stats/platforms")
async def platform_stats(db: AsyncSession = Depends(get_db)):
    """Count of jobs per platform."""
    stmt = select(Job.platform, func.count(Job.id).label("count")).group_by(Job.platform)
    result = await db.execute(stmt)
    rows = result.all()
    return [{"platform": r[0], "count": r[1]} for r in rows]


@router.get("/{job_id}", response_model=JobOut)
async def get_job(job_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Job).where(Job.id == job_id))
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@router.patch("/{job_id}/status", response_model=JobOut)
async def update_job_status(
    job_id: uuid.UUID,
    body: JobStatusUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Move a job to a different pipeline column."""
    result = await db.execute(select(Job).where(Job.id == job_id))
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    job.status = body.status
    await db.commit()
    await db.refresh(job)
    return job


@router.post("/rematch")
async def rematch_all_jobs(db: AsyncSession = Depends(get_db)):
    """Re-compute match scores for all jobs (admin utility)."""
    result = await db.execute(select(Job))
    jobs = result.scalars().all()
    updated = 0
    for job in jobs:
        data = compute_match_score(
            job_title=job.title,
            job_description=job.description or "",
            job_location=job.location or "",
            job_skills=job.required_skills or [],
        )
        job.match_score = data["match_score"]
        job.matching_skills = data["matching_skills"]
        job.missing_skills = data["missing_skills"]
        job.is_high_match = data["match_score"] >= settings.HIGH_PRIORITY_THRESHOLD
        updated += 1
    await db.commit()
    return {"message": f"Re-scored {updated} jobs."}
