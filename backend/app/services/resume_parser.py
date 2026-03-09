"""
Resume Parser Service
Extracts skills and key information from uploaded PDF/DOCX resumes.
"""
from __future__ import annotations
import re
import io
from typing import List, Tuple
from app.services.job_matcher import extract_skills_from_text, TECH_STACK_GROUPS


try:
    from pdfminer.high_level import extract_text as pdf_extract_text
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False

try:
    from docx import Document as DocxDocument
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False


SKILL_LEARNING_RESOURCES = {
    "docker": {
        "title": "Docker — Official Getting Started",
        "url": "https://docs.docker.com/get-started/",
        "platform": "Docker Docs",
    },
    "kubernetes": {
        "title": "Kubernetes for Beginners",
        "url": "https://kubernetes.io/docs/tutorials/",
        "platform": "Kubernetes.io",
    },
    "aws": {
        "title": "AWS Free Tier + Cloud Practitioner",
        "url": "https://aws.amazon.com/training/digital/aws-cloud-practitioner-essentials/",
        "platform": "AWS",
    },
    "system design": {
        "title": "System Design Primer",
        "url": "https://github.com/donnemartin/system-design-primer",
        "platform": "GitHub",
    },
    "postgresql": {
        "title": "PostgreSQL Tutorial",
        "url": "https://www.postgresqltutorial.com/",
        "platform": "PostgreSQL Tutorial",
    },
    "redis": {
        "title": "Redis University – Free Courses",
        "url": "https://university.redis.com/",
        "platform": "Redis University",
    },
    "celery": {
        "title": "Celery Docs – First Steps",
        "url": "https://docs.celeryq.dev/en/stable/getting-started/first-steps-with-celery.html",
        "platform": "Celery Docs",
    },
    "typescript": {
        "title": "TypeScript Handbook",
        "url": "https://www.typescriptlang.org/docs/",
        "platform": "TypeScript Docs",
    },
    "microservices": {
        "title": "Microservices patterns by Chris Richardson",
        "url": "https://microservices.io/",
        "platform": "microservices.io",
    },
    "graphql": {
        "title": "How to GraphQL",
        "url": "https://www.howtographql.com/",
        "platform": "HowToGraphQL",
    },
}

TRENDING_JOB_SKILLS = [
    "docker", "kubernetes", "aws", "system design", "postgresql",
    "redis", "celery", "typescript", "microservices", "graphql",
    "ci/cd", "github actions", "terraform",
]


def extract_text_from_pdf(file_bytes: bytes) -> str:
    if not PDF_AVAILABLE:
        return ""
    try:
        return pdf_extract_text(io.BytesIO(file_bytes)) or ""
    except Exception:
        return ""


def extract_text_from_docx(file_bytes: bytes) -> str:
    if not DOCX_AVAILABLE:
        return ""
    try:
        doc = DocxDocument(io.BytesIO(file_bytes))
        return "\n".join([para.text for para in doc.paragraphs])
    except Exception:
        return ""


def parse_resume(file_bytes: bytes, filename: str) -> Tuple[str, List[str]]:
    """
    Returns (full_text, extracted_skills_list).
    """
    filename_lower = filename.lower()
    if filename_lower.endswith(".pdf"):
        text = extract_text_from_pdf(file_bytes)
    elif filename_lower.endswith((".docx", ".doc")):
        text = extract_text_from_docx(file_bytes)
    else:
        # Try both
        text = extract_text_from_pdf(file_bytes)
        if not text.strip():
            text = extract_text_from_docx(file_bytes)

    skills = extract_skills_from_text(text)
    return text, skills


def analyze_resume_vs_job(resume_text: str, job_description: str):
    """
    Compare resume skills with job description skills.
    Returns a rich analysis dict.
    """
    resume_skills = extract_skills_from_text(resume_text)
    job_skills    = extract_skills_from_text(job_description)

    resume_set = set(s.lower() for s in resume_skills)
    job_set    = set(s.lower() for s in job_skills)

    matching = sorted(resume_set & job_set)
    missing  = sorted(job_set - resume_set)

    match_pct = (len(matching) / len(job_set) * 100) if job_set else 0.0

    suggestions = []
    for skill in missing:
        if skill in SKILL_LEARNING_RESOURCES:
            r = SKILL_LEARNING_RESOURCES[skill]
            suggestions.append(f"Learn {skill.title()}: {r['title']} ({r['platform']}) — {r['url']}")
        else:
            suggestions.append(f"Add '{skill}' to your resume or learn it to improve match.")

    return {
        "resume_skills": sorted(resume_skills),
        "job_skills": sorted(job_skills),
        "matching_skills": matching,
        "missing_skills": missing,
        "match_percentage": round(match_pct, 1),
        "suggestions": suggestions,
    }


def get_skill_gap(user_skills: List[str]) -> dict:
    """Compute skill gap between user profile and trending market demands."""
    user_set    = set(s.lower() for s in user_skills)
    missing     = [s for s in TRENDING_JOB_SKILLS if s not in user_set]
    resources   = {s: SKILL_LEARNING_RESOURCES.get(s, {}) for s in missing}

    return {
        "user_skills": sorted(user_skills),
        "trending_skills": TRENDING_JOB_SKILLS,
        "missing_trending": missing,
        "resources": resources,
    }
