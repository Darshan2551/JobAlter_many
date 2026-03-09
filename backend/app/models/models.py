"""
SQLAlchemy ORM models for the AI Job Hunter System.
"""
import uuid
from datetime import datetime
from sqlalchemy import (
    Column, String, Text, Integer, Float, Boolean,
    DateTime, ForeignKey, Enum as SAEnum, JSON
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.database import Base
import enum


class JobStatus(str, enum.Enum):
    NEW = "new"
    HIGH_MATCH = "high_match"
    SAVED = "saved"
    APPLIED = "applied"
    INTERVIEW = "interview"
    REJECTED = "rejected"
    OFFER = "offer"


class ApplicationStatus(str, enum.Enum):
    APPLIED = "Applied"
    INTERVIEW_SCHEDULED = "Interview Scheduled"
    REJECTED = "Rejected"
    OFFER = "Offer"


class Platform(str, enum.Enum):
    LINKEDIN = "LinkedIn"
    NAUKRI = "Naukri"
    INDEED = "Indeed"
    WELLFOUND = "Wellfound"
    FOUNDIT = "Foundit"
    CUTSHORT = "Cutshort"
    INSTAHYRE = "Instahyre"
    COMPANY = "Company Career Page"
    OTHER = "Other"


class Job(Base):
    __tablename__ = "jobs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(String(255), nullable=False, index=True)
    company = Column(String(255), nullable=False, index=True)
    location = Column(String(255), nullable=True)
    salary = Column(String(100), nullable=True)
    description = Column(Text, nullable=True)
    required_skills = Column(JSON, nullable=True)          # list[str]
    experience_required = Column(String(100), nullable=True)
    apply_link = Column(Text, nullable=False)
    platform = Column(String(50), nullable=False, index=True)
    posted_date = Column(DateTime, nullable=True)
    scraped_at = Column(DateTime, default=datetime.utcnow)

    # Matching
    match_score = Column(Float, nullable=True)              # 0–100
    matching_skills = Column(JSON, nullable=True)           # list[str]
    missing_skills = Column(JSON, nullable=True)            # list[str]
    is_high_match = Column(Boolean, default=False, index=True)
    is_high_priority = Column(Boolean, default=False)

    # Pipeline
    status = Column(String(50), default=JobStatus.NEW)

    # Unique constraint: avoid duplicate listings
    source_id = Column(String(512), nullable=True, unique=True, index=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    applications = relationship("Application", back_populates="job", cascade="all, delete-orphan")
    alerts = relationship("Alert", back_populates="job", cascade="all, delete-orphan")


class Application(Base):
    __tablename__ = "applications"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id = Column(UUID(as_uuid=True), ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False)
    status = Column(String(50), default=ApplicationStatus.APPLIED)
    applied_date = Column(DateTime, default=datetime.utcnow)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    job = relationship("Job", back_populates="applications")


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id = Column(UUID(as_uuid=True), ForeignKey("jobs.id", ondelete="CASCADE"), nullable=True)
    alert_type = Column(String(50), nullable=False)         # "new_match", "daily_digest", "reminder"
    message = Column(Text, nullable=False)
    sent_at = Column(DateTime, nullable=True)
    is_sent = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    job = relationship("Job", back_populates="alerts")


class UserProfile(Base):
    __tablename__ = "user_profiles"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    location = Column(String(255), nullable=True)
    preferred_roles = Column(JSON, nullable=True)           # list[str]
    skills = Column(JSON, nullable=True)                    # list[str]
    telegram_chat_id = Column(String(100), nullable=True)
    resume_text = Column(Text, nullable=True)
    resume_skills = Column(JSON, nullable=True)             # list[str]
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class TrendingSkill(Base):
    __tablename__ = "trending_skills"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    skill_name = Column(String(100), nullable=False, unique=True, index=True)
    demand_count = Column(Integer, default=0)
    trending_score = Column(Float, default=0.0)
    category = Column(String(100), nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
