"""Reed.co.uk jobs through its official API (B3: UK coverage beyond LinkedIn and a thin Indeed feed).

Needs a free API key from https://www.reed.co.uk/developers/jobseeker, saved as the REED_API_KEY
secret in GitHub (Settings -> Secrets and variables -> Actions). Without the key this source does
nothing. The key goes in a basic-auth header as the username with an empty password.
"""
from __future__ import annotations

import logging
import os
import re
from datetime import date

import requests

from ..http import session
from ..models import Job

log = logging.getLogger(__name__)
API = "https://www.reed.co.uk/api/1.0"


def api_key() -> str:
    return os.environ.get("REED_API_KEY", "").strip()


def _date(value: str | None) -> date | None:
    m = re.match(r"(\d{2})/(\d{2})/(\d{4})", value or "")
    if not m:
        return None
    try:
        return date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
    except ValueError:
        return None


def to_job(rec: dict, label: str) -> Job | None:
    title, job_id = rec.get("jobTitle"), rec.get("jobId")
    if not title or not job_id:
        return None
    url = rec.get("jobUrl") or f"https://www.reed.co.uk/jobs/{job_id}"
    salary = ""
    if rec.get("minimumSalary"):
        salary = f" Salary: £{int(rec['minimumSalary']):,}" + \
                 (f" - £{int(rec['maximumSalary']):,}" if rec.get("maximumSalary") else "") + " per annum."
    return Job(source="Reed", title=title, company=rec.get("employerName") or "",
               location=f"{rec.get('locationName') or ''}, United Kingdom".strip(", "), url=url,
               posted=_date(rec.get("date")), description=(rec.get("jobDescription") or "") + salary,
               search_term=label)


def search(role: dict, cfg: dict, stats: dict, get=None) -> list[Job]:
    """One search per role title, newest 100 (Reed returns at most 100 a request)."""
    key = api_key()
    if not key:
        return []
    get = get or _getter(key)
    per = (cfg.get("reed") or {}).get("results_per_search", 100)
    try:
        r = get(f"{API}/search", {"keywords": role["title"], "resultsToTake": per})
        r.raise_for_status()
        results = r.json().get("results") or []
    except (requests.RequestException, ValueError) as e:
        stats["errors"] += 1
        log.warning("Reed search %r failed: %s", role["title"], e)
        return []
    return [j for j in (to_job(rec, role["title"]) for rec in results) if j]


def fetch_description(job: Job, get=None) -> str:
    """The full ad, with the employer's own link when the application is on their site."""
    key = api_key()
    m = re.search(r"/(\d{5,})(?:[/?#]|$)", job.url)
    if not key or not m:
        return ""
    get = get or _getter(key)
    try:
        r = get(f"{API}/jobs/{m.group(1)}", {})
        r.raise_for_status()
        rec = r.json()
    except (requests.RequestException, ValueError) as e:
        log.info("Reed description fetch failed for %s: %s", job.url, e)
        return ""
    if rec.get("externalUrl") and not job.apply_url:
        job.apply_url = rec["externalUrl"]
    from bs4 import BeautifulSoup
    text = BeautifulSoup(rec.get("jobDescription") or "", "html.parser").get_text(" ", strip=True)
    if rec.get("yearlyMinimumSalary"):
        text += f" Salary: £{int(rec['yearlyMinimumSalary']):,} per annum."
    if rec.get("expirationDate"):
        text += f" Closing date: {rec['expirationDate']}."
    return text


def _getter(key: str):
    s = session()
    s.auth = (key, "")
    return lambda url, params: s.get(url, params=params, timeout=30)
