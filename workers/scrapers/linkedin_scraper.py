"""
LinkedIn Public Job Scraper
Scrapes LinkedIn public job search pages (no login required).
Only accesses publicly visible listings; respects platform policy.
"""
import logging
import re
from datetime import datetime
from typing import List
from bs4 import BeautifulSoup
from .base import normalize_job, safe_get, make_source_id

logger = logging.getLogger(__name__)

LINKEDIN_BASE = "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search"

LINKEDIN_SEARCHES = [
    {"keywords": "Python Developer", "location": "Bangalore", "f_TPR": "r86400"},
    {"keywords": "FastAPI Developer", "location": "India",     "f_TPR": "r86400"},
    {"keywords": "Backend Developer",  "location": "Bangalore", "f_TPR": "r86400"},
    {"keywords": "AI Engineer",        "location": "India",     "f_TPR": "r86400"},
    {"keywords": "Computer Vision Engineer", "location": "India", "f_TPR": "r86400"},
]


def scrape_linkedin() -> List[dict]:
    jobs = []
    seen_ids = set()

    for search in LINKEDIN_SEARCHES:
        for start in range(0, 25, 25):
            params = {**search, "start": str(start)}
            url = f"{LINKEDIN_BASE}?" + "&".join(f"{k}={v}" for k, v in params.items())
            resp = safe_get(url, timeout=20)
            if not resp:
                continue

            soup = BeautifulSoup(resp.text, "lxml")
            cards = soup.find_all("li")

            for card in cards:
                try:
                    title_el = card.find("h3", class_=re.compile("base-search-card__title|result-card__title"))
                    company_el = card.find("h4", class_=re.compile("base-search-card__subtitle"))
                    location_el = card.find("span", class_=re.compile("job-search-card__location"))
                    link_el = card.find("a", class_=re.compile("base-card__full-link|result-card__full-card-link"))
                    date_el = card.find("time")

                    if not title_el or not link_el:
                        continue

                    title = title_el.get_text(strip=True)
                    company = company_el.get_text(strip=True) if company_el else "Unknown"
                    location = location_el.get_text(strip=True) if location_el else search.get("location", "India")
                    apply_link = link_el.get("href", "").split("?")[0]

                    posted_date = None
                    if date_el and date_el.get("datetime"):
                        try:
                            posted_date = datetime.fromisoformat(date_el["datetime"])
                        except Exception:
                            pass

                    source_id = make_source_id("LinkedIn", apply_link)
                    if source_id in seen_ids:
                        continue
                    seen_ids.add(source_id)

                    jobs.append(normalize_job(
                        title=title,
                        company=company,
                        apply_link=apply_link,
                        platform="LinkedIn",
                        location=location,
                        posted_date=posted_date,
                        source_id=source_id,
                    ))
                except Exception as e:
                    logger.debug(f"[LinkedIn] card parse error: {e}")

    logger.info(f"[LinkedIn] Scraped {len(jobs)} jobs")
    return jobs
