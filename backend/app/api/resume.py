"""
Resume API Router — upload, parse, analyze vs job descriptions, skill gap.
"""
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional

from app.database import get_db
from app.models import UserProfile
from app.schemas import ResumeAnalyzeRequest, ResumeAnalyzeResponse, SkillGapResponse
from app.services.resume_parser import parse_resume, analyze_resume_vs_job, get_skill_gap
from app.config import settings

router = APIRouter(prefix="/api/resume", tags=["resume"])


@router.post("/upload")
async def upload_resume(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    """Upload a PDF/DOCX resume. Extracts text and skills, stores in DB."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    content = await file.read()
    text, skills = parse_resume(content, file.filename)

    if not text.strip():
        raise HTTPException(
            status_code=422,
            detail="Could not extract text from the resume. Please upload a text-based PDF or DOCX."
        )

    # Update or create user profile
    result = await db.execute(select(UserProfile))
    profile = result.scalars().first()

    if profile:
        profile.resume_text = text
        profile.resume_skills = skills
    else:
        profile = UserProfile(
            name=settings.USER_NAME,
            location=settings.USER_LOCATION,
            preferred_roles=settings.user_preferred_roles_list,
            skills=settings.user_skills_list,
            resume_text=text,
            resume_skills=skills,
        )
        db.add(profile)

    await db.commit()

    return {
        "message": "Resume uploaded and parsed successfully",
        "filename": file.filename,
        "extracted_skills": skills,
        "skill_count": len(skills),
    }


@router.post("/analyze", response_model=ResumeAnalyzeResponse)
async def analyze_resume(
    body: ResumeAnalyzeRequest,
    db: AsyncSession = Depends(get_db),
):
    """Compare the stored resume against a given job description."""
    result = await db.execute(select(UserProfile))
    profile = result.scalars().first()

    if not profile or not profile.resume_text:
        # Fallback: use settings skills as proxy
        resume_text = " ".join(settings.user_skills_list)
    else:
        resume_text = profile.resume_text

    data = analyze_resume_vs_job(resume_text, body.job_description)
    return ResumeAnalyzeResponse(**data)


@router.get("/skill-gap", response_model=SkillGapResponse)
async def skill_gap(db: AsyncSession = Depends(get_db)):
    """Return gap between user skills and trending market demands."""
    result = await db.execute(select(UserProfile))
    profile = result.scalars().first()

    user_skills = (
        profile.skills if profile and profile.skills
        else settings.user_skills_list
    )
    data = get_skill_gap(user_skills)
    return SkillGapResponse(**data)
