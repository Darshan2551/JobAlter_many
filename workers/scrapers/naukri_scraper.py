"""
Naukri.com Public Scraper
Scrapes Naukri public job search results using HTTP requests + BeautifulSoup.
Only accesses publicly visible pages.
"""
import logging
import json
from datetime import datetime
from typing import List
from bs4 import BeautifulSoup
from .base import normalize_job, safe_get, make_source_id

logger = logging.getLogger(__name__)

NAUKRI_SEARCHES = [
    ("python-developer-jobs", "1", "bangalore"),
    ("fastapi-developer-jobs", "1", ""),
    ("backend-developer-jobs", "1", "bangalore"),
    ("ai-engineer-jobs", "1", "bangalore"),
    ("computer-vision-jobs", "1", ""),
    ("full-stack-developer-jobs", "1", "bangalore"),
]


def scrape_naukri() -> List[dict]:
    jobs = []
    seen_ids = set()

    for slug, page, city in NAUKRI_SEARCHES:
        url = f"https://www.naukri.com/{slug}-{page}"
        if city:
            url += f"-in-{city}"

        resp = safe_get(url)
        if not resp:
            continue

        soup = BeautifulSoup(resp.text, "lxml")

        # Naukri embeds job data in a script tag as JSON
        script_tags = soup.find_all("script", type="application/ld+json")
        for script in script_tags:
            try:
                data = json.loads(script.string or "")
                if isinstance(data, list):
                    items = data
                elif isinstance(data, dict) and data.get("@type") == "ItemList":
                    items = data.get("itemListElement", [])
                else:
                    items = []

                for item in items:
                    job_data = item.get("item", item)
                    if job_data.get("@type") != "JobPosting":
                        continue

                    title = job_data.get("title", "Unknown")
                    company = job_data.get("hiringOrganization", {}).get("name", "Unknown")
                    location_obj = job_data.get("jobLocation", {})
                    loc = location_obj.get("address", {}).get("addressLocality", "India") if isinstance(location_obj, dict) else "India"
                    salary = job_data.get("baseSalary", {}).get("value", {}).get("value", "")
                    description = job_data.get("description", "")
                    apply_link = job_data.get("url", "")
                    date_str = job_data.get("datePosted", "")

                    posted_date = None
                    if date_str:
                        try:
                            posted_date = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
                        except Exception:
                            pass

                    if not apply_link:
                        continue

                    source_id = make_source_id("Naukri", apply_link)
                    if source_id in seen_ids:
                        continue
                    seen_ids.add(source_id)

                    jobs.append(normalize_job(
                        title=title,
                        company=company,
                        apply_link=apply_link,
                        platform="Naukri",
                        location=str(loc),
                        salary=str(salary) if salary else "",
                        description=description,
                        posted_date=posted_date,
                        source_id=source_id,
                    ))
            except Exception as e:
                logger.debug(f"[Naukri] JSON parse error: {e}")

        # Also try card-based HTML fallback
        job_cards = soup.select("article.jobTuple")
        for card in job_cards:
            try:
                title_el = card.select_one("a.title")
                company_el = card.select_one("a.subTitle")
                loc_el = card.select_one("li.location")
                link = title_el["href"] if title_el else ""
                if not link:
                    continue

                source_id = make_source_id("Naukri", link)
                if source_id in seen_ids:
                    continue
                seen_ids.add(source_id)

                jobs.append(normalize_job(
                    title=title_el.get_text(strip=True) if title_el else "Unknown",
                    company=company_el.get_text(strip=True) if company_el else "Unknown",
                    apply_link=link,
                    platform="Naukri",
                    location=loc_el.get_text(strip=True) if loc_el else city or "India",
                    source_id=source_id,
                ))
            except Exception as e:
                logger.debug(f"[Naukri] Card parse error: {e}")

    logger.info(f"[Naukri] Scraped {len(jobs)} jobs")
    return jobs
