"""
AI Job Matching Engine
Computes a weighted match score between a job posting and the user profile.

Scoring weights:
  - Skill overlap          : 50%
  - Tech stack relevance   : 20%
  - Experience level       : 15%
  - Location preference    : 15%
"""
from __future__ import annotations
import re
from typing import List, Tuple, Dict, Optional
from app.config import settings


# ── Tech Stack Categories ──────────────────────────────────────────────────────
TECH_STACK_GROUPS = {
    "backend": ["python", "fastapi", "flask", "django", "node.js", "express", "express.js",
                "spring", "laravel", "php", "rest", "rest apis", "graphql", "grpc"],
    "frontend": ["react", "next.js", "vue", "angular", "html", "css", "javascript",
                 "typescript", "tailwind"],
    "database": ["mysql", "postgresql", "mongodb", "redis", "sqlite", "elasticsearch",
                 "cassandra", "dynamodb"],
    "ai_ml": ["tensorflow", "pytorch", "keras", "scikit-learn", "langchain", "openai",
              "opencv", "mediapipe", "computer vision", "nlp", "machine learning",
              "deep learning", "yolo"],
    "cloud_devops": ["aws", "gcp", "azure", "docker", "kubernetes", "ci/cd", "github actions"],
    "iot": ["raspberry pi", "iot", "arduino", "embedded"],
}

EXPERIENCE_KEYWORDS = {
    "junior": [r"\bfresher\b", r"\bentry.?level\b", r"0[\-–]1\s*year", r"0[\-–]2\s*year",
               r"\bjunior\b", r"\bintern\b"],
    "mid":    [r"1[\-–]3\s*year", r"2[\-–]4\s*year", r"2[\-–]5\s*year",
               r"\bmid.?level\b", r"\bintermediate\b"],
    "senior": [r"5\+\s*year", r"6\+\s*year", r"\bsenior\b", r"\blead\b", r"\bstaff\b"],
}

LOCATION_KEYWORDS_MATCH = [
    "karnataka", "bangalore", "bengaluru", "india",
    "remote", "work from home", "wfh", "pan india",
]


def normalize(text: str) -> str:
    return text.lower().strip()


def extract_skills_from_text(text: str) -> List[str]:
    """
    Naive keyword-based skill extraction from a job description or resume text.
    Returns lowercase skill strings.
    """
    all_known_skills = []
    for group in TECH_STACK_GROUPS.values():
        all_known_skills.extend(group)
    # Also include common standalone keywords
    extra = [
        "python", "java", "golang", "rust", "c++", "c#", "ruby", "php",
        "sql", "nosql", "api", "microservices", "docker", "git", "linux",
        "tensorflow", "pytorch", "langchain", "opencv","fastapi","flask",
        "django", "react", "angular", "vue", "next.js", "node.js",
        "postgresql", "mysql", "mongodb", "redis", "rabbitmq", "celery",
        "kubernetes", "aws", "gcp", "azure", "mediapipe",
    ]
    all_known_skills = list(set(all_known_skills + extra))

    found = []
    text_lower = normalize(text)
    for skill in all_known_skills:
        # word-boundary aware search
        pattern = r'\b' + re.escape(skill) + r'\b'
        if re.search(pattern, text_lower):
            found.append(skill)
    return found


def _skill_overlap_score(
    user_skills: List[str],
    job_skills: List[str],
) -> Tuple[float, List[str], List[str]]:
    """Returns (normalised 0–1 score, matching_skills, missing_skills)."""
    if not job_skills:
        return 0.5, [], []

    user_set = set(normalize(s) for s in user_skills)
    job_set  = set(normalize(s) for s in job_skills)

    matching = list(user_set & job_set)
    missing  = list(job_set - user_set)

    score = len(matching) / len(job_set) if job_set else 0.5
    return min(score, 1.0), matching, missing


def _tech_stack_score(user_skills: List[str], job_text: str) -> float:
    """
    Check which tech-stack groups the user matches against the job.
    Returns normalised 0–1 score.
    """
    user_lower = [normalize(s) for s in user_skills]
    job_lower  = normalize(job_text)

    matched_groups = 0
    relevant_groups = 0

    for group, keywords in TECH_STACK_GROUPS.items():
        # Does the job mention this group?
        job_has_group = any(kw in job_lower for kw in keywords)
        if not job_has_group:
            continue
        relevant_groups += 1
        # Does the user have skills in this group?
        user_has_group = any(kw in user_lower for kw in keywords)
        if user_has_group:
            matched_groups += 1

    if relevant_groups == 0:
        return 0.5
    return matched_groups / relevant_groups


def _experience_score(user_skills: List[str], job_description: str) -> float:
    """
    Junior-friendly heuristic. Returns 0–1.
    Darshan targets junior/mid roles so fresher/0-2yr postings score highest.
    """
    job_text = normalize(job_description)
    for level, patterns in EXPERIENCE_KEYWORDS.items():
        for pat in patterns:
            if re.search(pat, job_text):
                if level == "junior":
                    return 1.0
                elif level == "mid":
                    return 0.8
                else:  # senior
                    return 0.3
    # No explicit experience mentioned → neutral
    return 0.7


def _location_score(job_location: str, job_description: str) -> float:
    """Returns 1.0 if job is in Karnataka/Bangalore/Remote, else 0.3."""
    combined = normalize(f"{job_location} {job_description}")
    for kw in LOCATION_KEYWORDS_MATCH:
        if kw in combined:
            return 1.0
    return 0.3


def compute_match_score(
    job_title: str,
    job_description: str,
    job_location: str,
    job_skills: List[str],
    user_skills: Optional[List[str]] = None,
) -> Dict:
    """
    Primary entry point. Returns a dict with all scoring details.
    """
    if user_skills is None:
        user_skills = settings.user_skills_list

    # === Skill overlap (50%) ===
    # If no skills listed in the job, extract them from the description
    if not job_skills:
        job_skills = extract_skills_from_text(job_description or "")

    overlap, matching_skills, missing_skills = _skill_overlap_score(user_skills, job_skills)
    skill_score = overlap * 50.0

    # === Tech stack (20%) ===
    ts = _tech_stack_score(user_skills, (job_description or "") + " " + " ".join(job_skills))
    ts_score = ts * 20.0

    # === Experience level (15%) ===
    exp = _experience_score(user_skills, job_description or "")
    exp_score = exp * 15.0

    # === Location (15%) ===
    loc = _location_score(job_location or "", job_description or "")
    loc_score = loc * 15.0

    total = skill_score + ts_score + exp_score + loc_score

    return {
        "match_score": round(total, 1),
        "matching_skills": matching_skills,
        "missing_skills": missing_skills,
        "skill_overlap_score": round(overlap * 100, 1),
        "tech_stack_score": round(ts * 100, 1),
        "experience_score": round(exp * 100, 1),
        "location_score": round(loc * 100, 1),
    }
