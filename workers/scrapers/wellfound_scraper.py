"""
Wellfound (AngelList) Public Scraper — Python/AI startup jobs
Uses public search pages.
"""
import logging
from typing import List
from bs4 import BeautifulSoup
from .base import normalize_job, safe_get, make_source_id

logger = logging.getLogger(__name__)

WELLFOUND_SEARCHES = [
    "https://wellfound.com/jobs?q=python&location=India",
    "https://wellfound.com/jobs?q=fastapi&location=India",
    "https://wellfound.com/jobs?q=backend+developer&location=India",
    "https://wellfound.com/jobs?q=ai+engineer&location=India",
]


def scrape_wellfound() -> List[dict]:
    jobs = []
    seen_ids = set()

    for url in WELLFOUND_SEARCHES:
        resp = safe_get(url, timeout=20)
        if not resp:
            continue

        soup = BeautifulSoup(resp.text, "lxml")

        # Wellfound job cards
        cards = soup.select("div[data-test='StartupResult'], .job-listing, article")
        for card in cards:
            try:
                title_el = card.select_one("a[data-test='job-title'], h2 a, h3 a, .job-title")
                company_el = card.select_one("[data-test='company-name'], .company-name, h4")
                loc_el = card.select_one("[data-test='location'], .location")

                if not title_el:
                    continue

                title = title_el.get_text(strip=True)
                href = title_el.get("href", "")
                if not href:
                    continue
                if not href.startswith("http"):
                    href = "https://wellfound.com" + href

                company = company_el.get_text(strip=True) if company_el else "Startup"
                location = loc_el.get_text(strip=True) if loc_el else "India"

                source_id = make_source_id("Wellfound", href)
                if source_id in seen_ids:
                    continue
                seen_ids.add(source_id)

                jobs.append(normalize_job(
                    title=title,
                    company=company,
                    apply_link=href,
                    platform="Wellfound",
                    location=location,
                    source_id=source_id,
                ))
            except Exception as e:
                logger.debug(f"[Wellfound] card error: {e}")

    logger.info(f"[Wellfound] Scraped {len(jobs)} jobs")
    return jobs
