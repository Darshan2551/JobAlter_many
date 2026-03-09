"""
Pydantic schemas for request/response validation.
"""
from pydantic import BaseModel, HttpUrl, Field
from typing import Optional, List, Any
from datetime import datetime
import uuid


# ── Job Schemas ───────────────────────────────────────────────────────────────

class JobBase(BaseModel):
    title: str
    company: str
    location: Optional[str] = None
    salary: Optional[str] = None
    description: Optional[str] = None
    required_skills: Optional[List[str]] = []
    experience_required: Optional[str] = None
    apply_link: str
    platform: str
    posted_date: Optional[datetime] = None
    source_id: Optional[str] = None


class JobCreate(JobBase):
    pass


class JobOut(JobBase):
    id: uuid.UUID
    match_score: Optional[float] = None
    matching_skills: Optional[List[str]] = []
    missing_skills: Optional[List[str]] = []
    is_high_match: bool = False
    is_high_priority: bool = False
    status: str = "new"
    scraped_at: datetime
    created_at: datetime

    class Config:
        from_attributes = True


class JobStatusUpdate(BaseModel):
    status: str


# ── Application Schemas ───────────────────────────────────────────────────────

class ApplicationCreate(BaseModel):
    job_id: uuid.UUID
    status: str = "Applied"
    notes: Optional[str] = None


class ApplicationUpdate(BaseModel):
    status: Optional[str] = None
    notes: Optional[str] = None


class ApplicationOut(BaseModel):
    id: uuid.UUID
    job_id: uuid.UUID
    status: str
    applied_date: datetime
    notes: Optional[str] = None
    job: Optional[JobOut] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# ── Resume Schemas ─────────────────────────────────────────────────────────────

class ResumeAnalyzeRequest(BaseModel):
    job_description: str


class ResumeAnalyzeResponse(BaseModel):
    resume_skills: List[str]
    job_skills: List[str]
    matching_skills: List[str]
    missing_skills: List[str]
    match_percentage: float
    suggestions: List[str]


class SkillGapResponse(BaseModel):
    user_skills: List[str]
    trending_skills: List[str]
    missing_trending: List[str]
    resources: dict


# ── Analytics Schemas ─────────────────────────────────────────────────────────

class StatsOut(BaseModel):
    total_jobs: int
    high_match_jobs: int
    jobs_applied: int
    jobs_saved: int
    interviews_scheduled: int
    jobs_today: int


class PlatformStats(BaseModel):
    platform: str
    count: int


class TrendingSkillOut(BaseModel):
    skill_name: str
    demand_count: int
    trending_score: float
    category: Optional[str] = None


# ── User Profile Schemas ──────────────────────────────────────────────────────

class UserProfileOut(BaseModel):
    id: uuid.UUID
    name: str
    location: Optional[str] = None
    preferred_roles: Optional[List[str]] = []
    skills: Optional[List[str]] = []
    telegram_chat_id: Optional[str] = None
    resume_skills: Optional[List[str]] = []

    class Config:
        from_attributes = True


class UserProfileUpdate(BaseModel):
    name: Optional[str] = None
    location: Optional[str] = None
    preferred_roles: Optional[List[str]] = None
    skills: Optional[List[str]] = None
    telegram_chat_id: Optional[str] = None


# ── Match Schemas ─────────────────────────────────────────────────────────────

class MatchResult(BaseModel):
    match_score: float
    matching_skills: List[str]
    missing_skills: List[str]
    skill_overlap_score: float
    tech_stack_score: float
    experience_score: float
    location_score: float
