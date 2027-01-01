"""Reads the banks' Workday careers sites from your own computer.

Workday refuses GitHub's servers (429 Too Many Requests since 16 Nov 2026) but not a home
connection. The "Workday from my computer" workflow runs this on a self-hosted runner (your PC),
a little before each digest run, and commits data/workday_jobs.json. The digest run on GitHub
then uses those jobs instead of asking Workday itself (see main.workday_from_file).

It also runs the main LinkedIn searches (every role in linkedin_locations: Worldwide and the UK)
and saves them to data/linkedin_jobs.json with their job ads. LinkedIn started refusing most of
GitHub's requests in late December 2026 (4,766 jobs a run fell to 778); a home connection is
refused far less. While that file is under 8 hours old the digest skips those searches, so GitHub
only makes the rest (rotating countries, remote, target firms) and is refused less too.

Run by hand with:  python -m jobscraper.workday_local            (Workday and LinkedIn)
                   python -m jobscraper.workday_local --workday-only
"""
from __future__ import annotations

import json
import logging
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import yaml

from . import filters, institutions
from .sources import careers, linkedin
from .util import save_text

log = logging.getLogger("jobscraper.workday_local")
ROOT = Path(__file__).resolve().parent.parent
FILE = ROOT / "data" / "workday_jobs.json"
LINKEDIN_FILE = ROOT / "data" / "linkedin_jobs.json"
LINKEDIN_MAX_DESCRIPTIONS = 250
# A home connection isn't refused, but Workday is still asked politely: this many seconds
# between requests (GitHub's runs use careers.WORKDAY_GAP, 15 s).
LOCAL_GAP = 4.0
PAGES = 3           # up to 60 newest postings a site, stopping at the age limit
MAX_DESCRIPTIONS = 300   # a run finds ~150 matching postings; each ad is one request, 4 s apart


# Windows SetThreadExecutionState flags: "keep the computer awake until told otherwise".
_ES_CONTINUOUS = 0x80000000
_ES_SYSTEM_REQUIRED = 0x00000001


def keep_awake(on: bool) -> bool:
    """Stops Windows from going to sleep while a run is in progress (on=False allows it again).

    A run takes about 20 minutes. When the computer fell asleep part-way through, GitHub lost
    touch with the runner and marked the run failed ("The self-hosted runner lost communication
    with the server", 16 and 19 Dec 2026). This asks Windows to postpone idle sleep, the same way
    a video player does; closing the lid or choosing Sleep still puts it to sleep. Does nothing
    on macOS or Linux. Returns True when Windows accepted the request.
    """
    if sys.platform != "win32":
        return False
    try:
        import ctypes
        flags = _ES_CONTINUOUS | (_ES_SYSTEM_REQUIRED if on else 0)
        return bool(ctypes.windll.kernel32.SetThreadExecutionState(flags))
    except Exception as e:  # never stop a run over this
        log.warning("Could not keep the computer awake: %s", e)
        return False


def run() -> dict:
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
    roles = yaml.safe_load((ROOT / "roles.yaml").read_text(encoding="utf-8"))["roles"]
    matcher = filters.RoleMatcher(roles)
    careers.WORKDAY_GAP = LOCAL_GAP
    sites = [x for x in careers.load_sites() if x["platform"] == "workday"]
    found, errors = [], {}
    for site in sites:
        try:
            jobs = careers.fetch_site(site, {**cfg, "workday_pages": PAGES})
        except Exception as e:  # one site failing doesn't stop the others
            errors[site["institution"]] = str(e)[:200]
            if careers._workday_blocked.is_set():
                log.warning("Workday refuses this computer too; stopping")
                break
            continue
        log.info("%s: %d recent postings", site["institution"], len(jobs))
        found.extend(jobs)
    # Only postings whose title fits a target role get their full ad read (one request each):
    # the digest run can't read Workday ads itself, and needs them for the experience,
    # qualification and sponsorship checks and the Tailor CV links.
    wanted = [j for j in found if matcher.match(j.title, institutions.match(j.company), company=j.company)]
    for job in wanted[:MAX_DESCRIPTIONS]:
        job.description = careers.fetch_description(job)
    out = {
        "fetched_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "sites": len(sites),
        "errors": errors,
        "jobs": [{**j.to_dict(), "description": j.description} for j in wanted],
    }
    FILE.parent.mkdir(parents=True, exist_ok=True)
    save_text(FILE, json.dumps(out, indent=0, sort_keys=True, ensure_ascii=False))
    log.info("Saved %d matching postings from %d sites (%d failed) to %s",
             len(wanted), len(sites) - len(errors), len(errors), FILE)
    return out


def run_linkedin(cfg: dict | None = None, roles: list[dict] | None = None, search=None, read=None) -> dict:
    """The digest's main LinkedIn searches, run from your computer, with the matching jobs' ads."""
    cfg = cfg or yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
    roles = roles if roles is not None else yaml.safe_load((ROOT / "roles.yaml").read_text(encoding="utf-8"))["roles"]
    search = search or linkedin.search
    read = read or linkedin.fetch_description
    matcher = filters.RoleMatcher(roles)
    found: dict[str, object] = {}
    stats = {"errors": 0}
    searches = 0
    for loc in cfg.get("linkedin_locations", ["Worldwide"]):
        for role in roles:
            searches += 1
            for job in search(role, cfg, stats, loc):
                found.setdefault(job.url, job)
    wanted = [j for j in found.values()
              if matcher.match(j.title, institutions.match(j.company), company=j.company)
              and not filters.is_senior(j.title, cfg["senior_title_words"], institutions.match(j.company))
              and not filters.is_student_only(j.title, cfg.get("first_student_intake_year"))
              and not filters.is_excluded_location(j.location, cfg["excluded_locations"])]
    for job in wanted[:LINKEDIN_MAX_DESCRIPTIONS]:
        job.description = (read(job) or "")[:5000]  # enough for the checks; keeps the file (and repo) small
    out = {
        "fetched_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "searches": searches,
        "failed_requests": stats["errors"],
        "jobs": [{**j.to_dict(), "description": j.description} for j in wanted],
    }
    save_text(LINKEDIN_FILE, json.dumps(out, indent=0, sort_keys=True, ensure_ascii=False))
    log.info("Saved %d matching LinkedIn postings from %d searches (%d failed requests) to %s",
             len(wanted), searches, stats["errors"], LINKEDIN_FILE)
    return out


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    started = time.monotonic()
    if keep_awake(True):
        log.info("Keeping the computer awake until the run ends")
    try:
        run()
        if "--workday-only" not in sys.argv:
            try:
                run_linkedin()
            except Exception as e:  # Workday's file is already saved; LinkedIn failing mustn't lose it
                log.warning("LinkedIn searches failed: %s", e)
    finally:
        keep_awake(False)
    log.info("Took %.0f s", time.monotonic() - started)
