"""
Common scraper utilities shared by all platform scrapers.
"""
import hashlib
import sys
import os
import logging
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

import requests
from fake_useragent import UserAgent
from datetime import datetime
from typing import Optional

logger = logging.getLogger(__name__)

ua = UserAgent()


def get_headers() -> dict:
    return {
        "User-Agent": ua.random,
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-IN,en;q=0.9",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
    }


def safe_get(url: str, timeout: int = 15, **kwargs) -> Optional[requests.Response]:
    try:
        resp = requests.get(url, headers=get_headers(), timeout=timeout, **kwargs)
        resp.raise_for_status()
        return resp
    except Exception as e:
        logger.warning(f"[scraper] GET {url} failed: {e}")
        return None


def make_source_id(platform: str, identifier: str) -> str:
    """Create a stable unique ID to prevent duplicate job storage."""
    raw = f"{platform}::{identifier}"
    return hashlib.sha256(raw.encode()).hexdigest()


def normalize_job(
    title: str,
    company: str,
    apply_link: str,
    platform: str,
    location: str = "",
    salary: str = "",
    description: str = "",
    required_skills: list = None,
    experience_required: str = "",
    posted_date: Optional[datetime] = None,
    source_id: str = None,
) -> dict:
    """Return a normalised job dict ready for DB insertion."""
    if source_id is None:
        source_id = make_source_id(platform, apply_link)
    return {
        "title": title.strip(),
        "company": company.strip(),
        "location": location.strip(),
        "salary": salary.strip(),
        "description": description.strip(),
        "required_skills": required_skills or [],
        "experience_required": experience_required.strip(),
        "apply_link": apply_link.strip(),
        "platform": platform,
        "posted_date": posted_date,
        "source_id": source_id,
    }
