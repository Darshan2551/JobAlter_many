"""
Indeed Job Scraper — uses the public RSS feed (no authentication required).
URL: https://in.indeed.com/rss?q=python+fastapi&l=Bangalore&fromage=1
Respects robots.txt: Indeed allows RSS access.
"""
import feedparser
import logging
from datetime import datetime
from email.utils import parsedate_to_datetime
from typing import List
from .base import normalize_job, make_source_id

logger = logging.getLogger(__name__)

INDEED_RSS_SEARCHES = [
    ("python developer", "Bangalore"),
    ("fastapi developer", "India"),
    ("backend developer python", "Bangalore"),
    ("ai engineer", "Bangalore"),
    ("computer vision engineer", "India"),
    ("full stack developer python", "Bangalore"),
    ("python remote", ""),
]

def scrape_indeed() -> List[dict]:
    jobs = []
    seen_ids = set()

    for query, location in INDEED_RSS_SEARCHES:
        q_encoded = query.replace(" ", "+")
        loc_encoded = location.replace(" ", "+")
        url = f"https://in.indeed.com/rss?q={q_encoded}&l={loc_encoded}&fromage=1&sort=date"

        logger.info(f"[Indeed] Fetching: {url}")
        feed = feedparser.parse(url)

        for entry in feed.entries:
            link = entry.get("link", "")
            source_id = make_source_id("Indeed", link)
            if source_id in seen_ids:
                continue
            seen_ids.add(source_id)

            # Parse publication date
            posted_date = None
            if hasattr(entry, "published"):
                try:
                    posted_date = parsedate_to_datetime(entry.published)
                except Exception:
                    pass

            title = entry.get("title", "Unknown Role")
            # Indeed RSS mixes "Title - Company" in title
            if " - " in title:
                parts = title.rsplit(" - ", 1)
                job_title = parts[0].strip()
                company = parts[1].strip() if len(parts) > 1 else "Unknown"
            else:
                job_title = title
                company = "Unknown"

            description = entry.get("summary", "")
            location_str = location or "India"

            jobs.append(normalize_job(
                title=job_title,
                company=company,
                apply_link=link,
                platform="Indeed",
                location=location_str,
                description=description,
                posted_date=posted_date,
                source_id=source_id,
            ))

    logger.info(f"[Indeed] Scraped {len(jobs)} jobs")
    return jobs
