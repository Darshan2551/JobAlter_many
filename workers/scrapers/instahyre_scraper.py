"""
Instahyre Public Scraper
"""
import logging
from typing import List
from bs4 import BeautifulSoup
from .base import normalize_job, safe_get, make_source_id

logger = logging.getLogger(__name__)

INSTAHYRE_SEARCHES = [
    "https://www.instahyre.com/search-jobs/?q=python+developer&l=Bangalore",
    "https://www.instahyre.com/search-jobs/?q=backend+developer&l=Bangalore",
    "https://www.instahyre.com/search-jobs/?q=ai+engineer",
]


def scrape_instahyre() -> List[dict]:
    jobs = []
    seen_ids = set()

    for url in INSTAHYRE_SEARCHES:
        resp = safe_get(url, timeout=20)
        if not resp:
            continue
        soup = BeautifulSoup(resp.text, "lxml")

        for card in soup.select(".job-listing, .opportunity-card, article, .job-card"):
            try:
                title_el = card.select_one("h2 a, h3 a, .job-title a, a.title")
                company_el = card.select_one(".company-name, .company, h4")
                loc_el = card.select_one(".location, .job-location")

                if not title_el:
                    continue

                href = title_el.get("href", "")
                if not href:
                    continue
                if not href.startswith("http"):
                    href = "https://www.instahyre.com" + href

                source_id = make_source_id("Instahyre", href)
                if source_id in seen_ids:
                    continue
                seen_ids.add(source_id)

                jobs.append(normalize_job(
                    title=title_el.get_text(strip=True),
                    company=company_el.get_text(strip=True) if company_el else "Unknown",
                    apply_link=href,
                    platform="Instahyre",
                    location=loc_el.get_text(strip=True) if loc_el else "India",
                    source_id=source_id,
                ))
            except Exception as e:
                logger.debug(f"[Instahyre] card error: {e}")

    logger.info(f"[Instahyre] Scraped {len(jobs)} jobs")
    return jobs
