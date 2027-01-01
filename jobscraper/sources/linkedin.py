"""LinkedIn public (logged-out) job search."""
from __future__ import annotations

import logging
import re
import threading
from datetime import date
from urllib.parse import unquote

from bs4 import BeautifulSoup

from ..http import polite_get, session
from ..models import Job

log = logging.getLogger(__name__)

SEARCH = "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search"
POSTING = "https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/{id}"
WORLDWIDE_GEO_ID = "92000000"


def build_keywords(keywords: list[str]) -> str:
    """One LinkedIn search per role: "A" OR "B" OR "C"."""
    return " OR ".join(f'"{k}"' for k in keywords)


# Pause between LinkedIn requests. Slower than other sites: LinkedIn rate-limits GitHub's servers.
SEARCH_DELAY = (2.0, 4.5)


def search(role: dict, cfg: dict, stats: dict, location: str = "Worldwide", max_age_days: int | None = None) -> list[Job]:
    """max_age_days: look-back for this search. Countries searched in rotation (every few days)
    look back further than max_age_days, so postings between their turns aren't missed (B2)."""
    extra = {"f_E": role["linkedin_levels"]} if role.get("linkedin_levels") else None
    return _search(build_keywords(role["keywords"]), role["title"], cfg, stats, location,
                   role.get("max_pages", cfg.get("linkedin_max_pages", 3)), extra=extra, max_age_days=max_age_days)


def search_remote(role: dict, cfg: dict, stats: dict) -> list[Job]:
    """Remote jobs anywhere in the world (LinkedIn's "Remote" workplace filter)."""
    jobs = _search(build_keywords(role["keywords"]), f"{role['title']} (remote)", cfg, stats, "Worldwide",
                   role.get("max_pages", cfg.get("linkedin_max_pages", 3)),
                   extra={"f_WT": "2", **({"f_E": role["linkedin_levels"]} if role.get("linkedin_levels") else {})})
    for job in jobs:
        job.remote = True
    return jobs


def search_company(company: str, cfg: dict, stats: dict) -> list[Job]:
    """Entry-level postings at one target institution, any title (the title filter runs later)."""
    return _search(f'"{company}"', f"firm: {company}", cfg, stats, "Worldwide",
                   cfg.get("linkedin_target_firm_pages", 2))


def _search(keywords: str, label: str, cfg: dict, stats: dict, location: str, max_pages: int,
            extra: dict | None = None, max_age_days: int | None = None) -> list[Job]:
    s = session()
    jobs: list[Job] = []
    seen: set[str] = set()
    params = {
        "keywords": keywords,
        "f_TPR": f"r{(max_age_days or cfg['max_age_days']) * 86400}",
        # 1 = Internship, 2 = Entry level. 3 ("Associate") is mid-level on LinkedIn (A2).
        "f_E": ",".join(str(x) for x in cfg.get("linkedin_experience_levels", [1, 2])),
        "sortBy": "DD",
        **(extra or {}),
    }
    if location.lower() == "worldwide":
        params["geoId"] = WORLDWIDE_GEO_ID
    else:
        params["location"] = location
    for page in range(max_pages):
        r = polite_get(s, SEARCH, params={**params, "start": page * 10}, delay=SEARCH_DELAY)
        if r is None:
            stats["errors"] += 1
            break
        cards = BeautifulSoup(r.text, "html.parser").select("div.base-search-card, div.job-search-card")
        page_jobs = [j for j in (_parse_card(c, label) for c in cards) if j]
        new = [j for j in page_jobs if j.url not in seen]
        if not new:
            break
        for j in new:
            seen.add(j.url)
        jobs.extend(new)
        if len(page_jobs) < 10:
            break
    return jobs


def _parse_card(card, label: str) -> Job | None:
    urn = card.get("data-entity-urn") or ""
    link = card.select_one("a.base-card__full-link, a[href*='/jobs/view/']")
    title = card.select_one(".base-search-card__title")
    if not link or not title:
        return None
    job_id = urn.rsplit(":", 1)[-1] if urn else ""
    url = link["href"].split("?")[0]
    if not job_id:
        job_id = url.rstrip("/").rsplit("-", 1)[-1]
    company = card.select_one(".base-search-card__subtitle")
    location = card.select_one(".job-search-card__location")
    when = card.select_one("time")
    posted = None
    if when and when.get("datetime"):
        try:
            posted = date.fromisoformat(when["datetime"][:10])
        except ValueError:
            pass
    return Job(
        source="LinkedIn",
        title=title.get_text(strip=True),
        company=company.get_text(strip=True) if company else "",
        location=location.get_text(strip=True) if location else "",
        url=f"https://www.linkedin.com/jobs/view/{job_id}" if job_id.isdigit() else url,
        posted=posted,
        search_term=label,
    )


def fetch_description(job: Job) -> str:
    job_id = job.url.rstrip("/").rsplit("/", 1)[-1]
    if not job_id.isdigit():
        return ""
    s = session()
    r = polite_get(s, POSTING.format(id=job_id), delay=(1.0, 2.5))
    if r is None:
        # 404/410: LinkedIn has taken the posting down, so treat it as closed.
        return CLOSED_MARKER if getattr(s, "last_status", None) in (404, 410) else ""
    if not job.apply_url:
        find_apply_url(job, r.text)
    soup = BeautifulSoup(r.text, "html.parser")
    body = soup.select_one(".show-more-less-html__markup, .description__text")
    criteria = " ".join(li.get_text(" ", strip=True) for li in soup.select(".description__job-criteria-item"))
    text = ((body.get_text(" ", strip=True) if body else "") + " " + criteria).strip()
    if "no longer accepting applications" in r.text.lower():
        text = f"{CLOSED_MARKER} {text}"
    return text


APPLY_STATS = {"employer link": 0, "easy apply": 0, "employer site, link hidden": 0}
_APPLY_LOCK = threading.Lock()  # D9: several threads read LinkedIn ads at once


def find_apply_url(job: Job, fragment: str) -> None:
    """Sets job.apply_url for "Apply on company website" jobs. LinkedIn only shows that link
    to signed-in visitors, so usually we can only tell which kind of apply it is."""
    url = external_apply_url(fragment)
    offsite = bool(url) or "offsite" in fragment
    job.easy_apply = not offsite
    job.apply_url = url
    with _APPLY_LOCK:
        APPLY_STATS["employer link" if url else "employer site, link hidden" if offsite else "easy apply"] += 1


def external_apply_url(page: str) -> str:
    """The employer's application page behind LinkedIn's "Apply on company website" button.
    Empty for Easy Apply jobs, which are applied for on LinkedIn itself."""
    m = re.search(r"externalApply/\d+\?url=([^&\"'\s]+)", page)
    if not m:
        return ""
    url = unquote(m.group(1))
    return url if url.startswith("http") else ""


def canary(cfg: dict) -> tuple[bool, str]:
    """D8: one known search at the start of a run. It must return at least CANARY_MIN cards with a
    title, company and link; if not, LinkedIn is blocking this run or changed its page layout, and
    the health report says so straight away instead of a run later."""
    stats = {"errors": 0}
    jobs = _search('"Risk Analyst"', "canary", cfg, stats, "United Kingdom", 1)
    good = [j for j in jobs if j.title and j.company and j.url]
    if len(good) >= CANARY_MIN:
        return True, f"{len(good)} cards"
    why = "refused (429)" if stats["errors"] else "cards found but fields missing (layout change?)" if jobs else "no cards"
    return False, f"test search returned {len(good)} usable cards: {why}"


CANARY_MIN = 5

# Put at the start of a description when the posting has closed.
CLOSED_MARKER = "[POSTING CLOSED]"
