"""
Foundit (formerly Monster India) Public Scraper
"""
import feedparser
import logging
from datetime import datetime
from email.utils import parsedate_to_datetime
from typing import List
from .base import normalize_job, safe_get, make_source_id
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

FOUNDIT_SEARCHES = [
    "https://www.foundit.in/srp/results?query=python+developer&locations=Bengaluru",
    "https://www.foundit.in/srp/results?query=backend+developer&locations=Bengaluru",
    "https://www.foundit.in/srp/results?query=ai+engineer&locations=India",
    "https://www.foundit.in/srp/results?query=fastapi+developer",
]


def scrape_foundit() -> List[dict]:
    jobs = []
    seen_ids = set()

    for url in FOUNDIT_SEARCHES:
        resp = safe_get(url, timeout=20)
        if not resp:
            continue

        soup = BeautifulSoup(resp.text, "lxml")

        for card in soup.select(".card-apply-content, .srpResultCardContainer, article"):
            try:
                title_el = card.select_one("h3 a, .jobTitle a, a.title")
                company_el = card.select_one(".company, .companyName, .jobCompany")
                loc_el = card.select_one(".location, .jobLocation")

                if not title_el:
                    continue

                href = title_el.get("href", "")
                if not href:
                    continue
                if not href.startswith("http"):
                    href = "https://www.foundit.in" + href

                source_id = make_source_id("Foundit", href)
                if source_id in seen_ids:
                    continue
                seen_ids.add(source_id)

                jobs.append(normalize_job(
                    title=title_el.get_text(strip=True),
                    company=company_el.get_text(strip=True) if company_el else "Unknown",
                    apply_link=href,
                    platform="Foundit",
                    location=loc_el.get_text(strip=True) if loc_el else "India",
                    source_id=source_id,
                ))
            except Exception as e:
                logger.debug(f"[Foundit] card error: {e}")

    logger.info(f"[Foundit] Scraped {len(jobs)} jobs")
    return jobs
