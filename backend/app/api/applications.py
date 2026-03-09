"""
Applications API Router — track job applications through their lifecycle.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from typing import List
import uuid

from app.database import get_db
from app.models import Application, Job
from app.schemas import ApplicationCreate, ApplicationUpdate, ApplicationOut

router = APIRouter(prefix="/api/applications", tags=["applications"])


@router.get("", response_model=List[ApplicationOut])
async def list_applications(db: AsyncSession = Depends(get_db)):
    stmt = (
        select(Application)
        .options(selectinload(Application.job))
        .order_by(Application.applied_date.desc())
    )
    result = await db.execute(stmt)
    return result.scalars().all()


@router.post("", response_model=ApplicationOut, status_code=201)
async def create_application(
    body: ApplicationCreate,
    db: AsyncSession = Depends(get_db),
):
    # Verify job exists
    job_result = await db.execute(select(Job).where(Job.id == body.job_id))
    if not job_result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Job not found")

    app = Application(**body.model_dump())
    db.add(app)

    # Also update job status to "applied"
    job_result2 = await db.execute(select(Job).where(Job.id == body.job_id))
    job = job_result2.scalar_one_or_none()
    if job:
        job.status = "applied"

    await db.commit()
    await db.refresh(app)

    # Reload with relationship
    result = await db.execute(
        select(Application)
        .options(selectinload(Application.job))
        .where(Application.id == app.id)
    )
    return result.scalar_one()


@router.put("/{app_id}", response_model=ApplicationOut)
async def update_application(
    app_id: uuid.UUID,
    body: ApplicationUpdate,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Application)
        .options(selectinload(Application.job))
        .where(Application.id == app_id)
    )
    app = result.scalar_one_or_none()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")

    for field, value in body.model_dump(exclude_none=True).items():
        setattr(app, field, value)

    # Sync job pipeline status if interview/rejected
    if body.status and app.job:
        status_map = {
            "Interview Scheduled": "interview",
            "Rejected": "rejected",
            "Offer": "offer",
            "Applied": "applied",
        }
        if body.status in status_map:
            app.job.status = status_map[body.status]

    await db.commit()
    await db.refresh(app)
    return app


@router.delete("/{app_id}", status_code=204)
async def delete_application(app_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Application).where(Application.id == app_id))
    app = result.scalar_one_or_none()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")
    await db.delete(app)
    await db.commit()
