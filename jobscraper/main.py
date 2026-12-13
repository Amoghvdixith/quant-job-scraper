"""Scrape, filter, export to Excel and email. Run with: python -m jobscraper.main"""
from __future__ import annotations

import argparse
import json
import re
import logging
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import yaml

from . import dedup, filters, institutions
from .excel import write_workbook
from .healer import Healer
from .mailer import build_email, send
from .models import Job
from .schedule import slot_number
from .sources import careers, efinancialcareers, google, government, hackathons, indeed, linkedin, startups
from .sponsor_registers import SponsorRegisters, country_of
from . import sponsor_registers

log = logging.getLogger("jobscraper")
ROOT = Path(__file__).resolve().parent.parent
STORE = ROOT / "data" / "jobs.json"
HACKATHON_STORE = ROOT / "data" / "hackathons.json"
# Job ads of the jobs in the email, for the Tailor CV links. Only listed jobs are kept, cut to
# DESCRIPTION_CHARS (the email link holds about that much), so the file stays small.
DESCRIPTIONS = ROOT / "data" / "descriptions.json"
DESCRIPTION_CHARS = 4000
STARTUP_STORE = ROOT / "data" / "startups.json"
HEALTH_STORE = ROOT / "data" / "health.json"
MAX_DESCRIPTION_FETCHES = 400
# Workday postings read from your own computer (see workday_local.py). Used instead of asking
# Workday from GitHub while they are at most this old.
WORKDAY_FILE = ROOT / "data" / "workday_jobs.json"
WORKDAY_FILE_MAX_AGE_HOURS = 8
KEEP_STORE_DAYS = 30


def rotate(items: list, per_run: int, slot: int) -> list:
    """A different slice of `items` each run, so everything is covered over a day or two."""
    if not items or per_run <= 0:
        return []
    if per_run >= len(items):
        return list(items)
    start = (slot * per_run) % len(items)
    return (items + items)[start:start + per_run]


def workday_from_file(now: datetime | None = None, path: Path | None = None) -> list[Job] | None:
    """Workday postings your computer read for this run (data/workday_jobs.json), or None when
    there is no such file or it is older than WORKDAY_FILE_MAX_AGE_HOURS."""
    path = path or WORKDAY_FILE
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        fetched = datetime.fromisoformat(data["fetched_utc"])
    except (FileNotFoundError, ValueError, KeyError):
        return None
    now = now or datetime.now(timezone.utc)
    if now - fetched > timedelta(hours=WORKDAY_FILE_MAX_AGE_HOURS):
        log.info("Workday file from your computer is from %s: too old, not used", data["fetched_utc"])
        return None
    jobs = []
    for rec in data.get("jobs", []):
        job = Job.from_dict(rec)
        job.description = rec.get("description", "")
        jobs.append(job)
    return jobs


def plan(cfg: dict, roles: list[dict], slot: int, workday_blocked: bool = False,
         workday_local: list[Job] | None = None) -> dict[str, list]:
    """Every search this run will make, grouped by site. Each site's searches run one after another.
    workday_blocked: Workday refused the last run, so the banks on Workday get LinkedIn company
    searches instead (they are normally left out because their own careers site is read).
    workday_local: Workday postings your computer read (workday_from_file). When given, the
    Workday sites aren't asked from GitHub and need no LinkedIn stand-ins."""
    if workday_local is not None:
        workday_blocked = False
    tasks: dict[str, list] = {}
    sources = cfg["sources"]
    if "linkedin" in sources:
        # Most important first: if LinkedIn rate-limits, the time budget cuts the end of the list.
        def by_location(locs):
            return [(f"{role['title']} @ {loc}", lambda st, role=role, loc=loc: linkedin.search(role, cfg, st, loc))
                    for loc in locs for role in roles]
        tasks["LinkedIn"] = by_location(cfg.get("linkedin_locations", ["Worldwide"]))
        # Countries where sponsorship is easiest after the UK (config.yaml: country_focus, group 2).
        tasks["LinkedIn"] += by_location(rotate(
            cfg.get("linkedin_priority_locations", []), cfg.get("linkedin_priority_locations_per_run", 1), slot))
        if cfg.get("linkedin_remote_search", True):
            tasks["LinkedIn"] += [
                (f"{role['title']} @ remote", lambda st, role=role: linkedin.search_remote(role, cfg, st))
                for role in roles
            ]
        if "government" in sources:
            tasks["LinkedIn"] += [
                (f"civil service {d}", lambda st, d=d: government.civil_service_search(d, cfg, st))
                for d in cfg.get("government", {}).get("civil_service_departments", [])
            ]
        firm_slots = cfg.get("linkedin_target_firms_per_run", 80)
        stand_ins: list[dict] = []
        if workday_blocked and "careers" in sources:
            # Workday blocks GitHub's servers (since 16 Nov 2026): search those banks on LinkedIn instead,
            # a few each run, ahead of the rotating locations so the time budget doesn't cut them.
            on_workday = {institutions.norm(x["institution"]) for x in careers.load_sites() if x["platform"] == "workday"}
            blocked = [i for i in institutions.load() if i["key"] in on_workday]
            stand_ins = rotate(blocked, min(cfg.get("linkedin_workday_firms_per_run", 12), firm_slots), slot)
            tasks["LinkedIn"] += [
                (f"firm {inst['name']} (Workday blocked)", lambda st, inst=inst: linkedin.search_company(inst["name"], cfg, st))
                for inst in stand_ins
            ]
        tasks["LinkedIn"] += by_location(rotate(
            cfg.get("linkedin_rotating_locations", []), cfg.get("linkedin_locations_per_run", 2), slot))
        if "careers" in sources or cfg.get("linkedin_target_firms_per_run"):
            have_site = {institutions.norm(x["institution"]) for x in careers.load_sites()}
            firms = [i for i in institutions.load() if i["key"] not in have_site]
            tasks["LinkedIn"] += [
                (f"firm {inst['name']}", lambda st, inst=inst: linkedin.search_company(inst["name"], cfg, st))
                for inst in rotate(firms, firm_slots - len(stand_ins), slot)
            ]
    if "google" in sources:
        tasks["Google Jobs"] = [(role["title"], lambda st, role=role: google.search(role, cfg, st)) for role in roles]
    if "efinancialcareers" in sources:
        tasks["eFinancialCareers"] = [
            (role["title"], lambda st, role=role: efinancialcareers.search(role, cfg, st)) for role in roles]
    if "indeed" in sources:
        countries = list(cfg.get("indeed_fixed_countries", [])) + rotate(
            cfg.get("indeed_priority_countries", []), 1, slot)
        countries += [c for c in rotate(cfg.get("indeed_countries", ["uk"]), cfg.get("indeed_countries_per_run", 3), slot)
                      if c not in countries]
        tasks["Indeed"] = [
            (f"{role['title']} @ {c}", lambda st, role=role, c=c: indeed.search(role, cfg, st, c))
            for c in countries for role in roles
        ]
    if "government" in sources:
        tasks["NHS Jobs"] = [
            (f"NHS {kw}", lambda st, kw=kw: government.nhs_search(kw, cfg, st))
            for kw in cfg.get("government", {}).get("nhs_keywords", [])
        ]
    if "careers" in sources:
        sites = careers.load_sites()
        if workday_local is not None:
            sites = [x for x in sites if x["platform"] != "workday"]
        tasks["Careers sites"] = [
            (site["institution"], lambda st, site=site: careers.fetch_site(site, cfg)) for site in sites]
        if workday_local is not None:
            tasks["Careers sites"].append((WORKDAY_LOCAL_TASK, lambda st: list(workday_local)))
    return tasks


WORKDAY_LOCAL_TASK = "Workday sites (read from your computer)"


def scrape(cfg: dict, roles: list[dict], slot: int, healer: Healer | None = None) -> tuple[list[Job], dict]:
    healer = healer or Healer(path=HEALTH_STORE, state={"runs": [], "sites": {}})
    blocked = healer.state.get("workday_blocked")
    if blocked is None:  # health.json from before this flag: judge by the Workday sites' last errors
        errs = [healer.state["sites"].get(x["institution"], {}).get("last_error", "")
                for x in careers.load_sites() if x["platform"] == "workday"]
        blocked = bool(errs) and sum("429" in e for e in errs) > len(errs) / 2
    local = workday_from_file() if "careers" in cfg.get("sources", []) else None
    if local is not None:
        log.info("Using %d Workday postings read from your computer", len(local))
        # Nothing is asked of Workday from GitHub this run, job ads included: an ad your computer
        # couldn't read is left as it is instead of waiting on a refusal.
        careers._workday_blocked.set()
    tasks = plan(cfg, roles, slot, workday_blocked=blocked, workday_local=local)
    stats = {label: {"found": 0, "errors": 0} for label in tasks}

    budget = cfg.get("source_time_budget_minutes", 40) * 60
    started = time.monotonic()

    def run(label: str) -> list[Job]:
        out: list[Job] = []
        for i, (name, fn) in enumerate(tasks[label]):
            # LinkedIn slows right down when it rate-limits; stop in time for the email.
            if time.monotonic() - started > budget:
                log.warning("%s | time budget used up, skipped the last %d searches", label, len(tasks[label]) - i)
                break
            found = healer.call(label, name, fn, stats[label])  # retries once; skips a site that keeps failing
            if found is None:
                stats[label]["errors"] += 1
                continue
            log.info("%s | %s | %d results", label, name, len(found))
            out.extend(found)
        stats[label]["found"] = len(out)
        return out

    def run_careers(label: str) -> list[Job]:
        # Careers sites are all different hosts, so they can run side by side.
        lock = threading.Lock()

        def one(item):
            name, fn = item
            found = healer.call_site(name, fn, stats[label])  # retries once; rests a site failing run after run
            if found is None:
                with lock:
                    stats[label]["errors"] += 1
                return []
            return found
        # Workday sites wait their turn at one shared gate (careers.WORKDAY_GAP apart), so they are
        # read one after another on their own thread instead of holding up the other sites' workers.
        on_workday = {x["institution"] for x in careers.load_sites() if x["platform"] == "workday"}
        workday = [t for t in tasks[label] if t[0] in on_workday]
        others = [t for t in tasks[label] if t[0] not in on_workday]
        with ThreadPoolExecutor(max_workers=8) as pool:
            slow = pool.submit(lambda: [j for item in workday for j in one(item)])
            out = [j for batch in pool.map(one, others) for j in batch] + slow.result()
        if workday:  # Workday was asked from GitHub this run (not when your computer read it)
            healer.state["workday_blocked"] = careers._workday_blocked.is_set()  # read by the next run's plan
        stats[label]["found"] = len(out)
        return out

    with ThreadPoolExecutor(max_workers=max(1, len(tasks))) as pool:
        futures = [pool.submit(run_careers if label == "Careers sites" else run, label) for label in tasks]
        results = [f.result() for f in futures]
    return [j for batch in results for j in batch], stats


def apply_filters(jobs: list[Job], cfg: dict, matcher: filters.RoleMatcher) -> dict[str, Job]:
    cutoff = date.today() - timedelta(days=cfg["max_age_days"])
    kept: dict[str, Job] = {}
    for job in jobs:
        if not job.title or not job.url:
            continue
        if job.posted is None and job.source != "LinkedIn":  # LinkedIn already filters by date server-side
            continue
        if job.posted and job.posted < cutoff:
            continue
        match = matcher.match(job.title, institutions.match(job.company), job.government)
        if not match:
            continue
        if filters.is_senior(job.title, cfg["senior_title_words"]):
            continue
        if job.government and filters.is_senior_government(job.title):
            continue
        if filters.is_excluded_location(job.location, cfg["excluded_locations"]):
            continue
        role, _ = match
        job.remote = job.remote or filters.is_remote(job.location, job.title)
        job.target_firm = institutions.match(job.company)
        job.role_id, job.role_title, job.category, job.tier = role["id"], role["title"], role["category"], role["tier"]
        if job.key in kept:
            existing = kept[job.key]
            if job.source not in existing.sources:
                existing.sources.append(job.source)
            existing.remote = existing.remote or job.remote
            existing.government = existing.government or job.government
            if not existing.apply_url:
                existing.apply_url = job.apply_url
            if not existing.description and job.description:
                existing.description = job.description
            existing.posted = existing.posted or job.posted
        else:
            job.sources = [job.source]
            kept[job.key] = job
    return kept


def load_store() -> dict[str, dict]:
    raw = json.loads(STORE.read_text()) if STORE.exists() else {}
    # Re-key in case the duplicate-matching rules changed since the jobs were saved.
    store: dict[str, dict] = {}
    for rec in raw.values():
        key = Job.from_dict(rec).key
        if key in store:
            kept = store[key]
            kept["sources"] = sorted(set(kept.get("sources", [])) | set(rec.get("sources", [])))
            kept["emailed"] = kept.get("emailed") or rec.get("emailed")
        else:
            store[key] = rec
    return store


def save_store(store: dict[str, dict]) -> None:
    cutoff = (datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(days=KEEP_STORE_DAYS)).isoformat()
    store = {k: v for k, v in store.items() if v.get("first_seen", "") >= cutoff}
    STORE.parent.mkdir(parents=True, exist_ok=True)
    STORE.write_text(json.dumps(store, indent=1, sort_keys=True))


def _clean_description(text: str | None) -> str:
    text = " ".join((text or "").split())
    if text.startswith(linkedin.CLOSED_MARKER):
        return ""
    return text[:DESCRIPTION_CHARS]


def load_descriptions() -> dict[str, str]:
    try:
        return json.loads(DESCRIPTIONS.read_text())
    except (FileNotFoundError, ValueError):
        return {}


def save_descriptions(descriptions: dict[str, str]) -> None:
    DESCRIPTIONS.parent.mkdir(parents=True, exist_ok=True)
    DESCRIPTIONS.write_text(json.dumps(descriptions, indent=0, sort_keys=True, ensure_ascii=False))


def fetch_full_description(job: Job) -> str:
    """The job's full text. Search results often only carry a short summary."""
    text = job.description or ""
    if len(text) >= 600:
        return text
    fetched = ""
    if "linkedin.com" in job.url:
        fetched = linkedin.fetch_description(job)
    elif "efinancialcareers" in job.url:
        fetched = efinancialcareers.fetch_description(job)
    elif "jobs.nhs.uk" in job.url:
        fetched = government.fetch_nhs_description(job)
    elif "myworkdayjobs.com" in job.url:
        fetched = careers.fetch_description(job)
    if fetched.startswith(linkedin.CLOSED_MARKER) and not text.startswith(linkedin.CLOSED_MARKER):
        return f"{linkedin.CLOSED_MARKER} {text}".strip()
    return fetched if len(fetched) > len(text) else text


def needs_reread(rec: dict) -> bool:
    """Saved jobs whose page has to be read once more: LinkedIn jobs saved before apply links
    were collected, and jobs saved before the qualification and experience checks.
    A closed posting is never read again."""
    if rec.get("sponsorship_evidence") == "posting closed":
        return False
    if "linkedin.com" in rec.get("url", "") and not rec.get("apply_url") and rec.get("easy_apply") is None:
        return True
    return (rec.get("qualification") is None or rec.get("experience") is None) and not rec.get("excluded")


def enrich(job: Job, text: str) -> None:
    """Fills in what we learn from the description."""
    job.description_checked = len(text) >= 200
    job.years_required = filters.years_required(text)
    job.experience = filters.experience_asked(text) if job.description_checked else None
    job.experience_preferred = filters.experience_preferred(text) if job.description_checked else ""
    job.qualification = filters.qualification_asked(text, job.title) if job.description_checked \
        else filters.qualification_asked("", job.title) or None
    job.sponsorship, job.sponsorship_evidence = filters.sponsorship(text) if text else ("Not checked", "")
    if text.startswith(linkedin.CLOSED_MARKER):
        job.sponsorship_evidence = "posting closed"


def rule_broken(job: Job, cfg: dict, matcher: filters.RoleMatcher, registers: SponsorRegisters) -> str | None:
    """Every rule a job must pass to be emailed. Checked again on each run, so
    changes to config.yaml or roles.yaml also apply to jobs found earlier."""
    if not matcher.match(job.title, job.target_firm, job.government):
        return "title doesn't match a target role"
    if filters.is_senior(job.title, cfg["senior_title_words"]) or \
            (job.government and filters.is_senior_government(job.title)):
        return "too senior"
    if filters.is_excluded_location(job.location, cfg["excluded_locations"]):
        return "excluded country"
    if job.years_required is not None and job.years_required > cfg["max_years_experience"]:
        return f"asks for {job.years_required}+ years"
    if job.experience and cfg.get("experience_filter", "any") == "any":
        return "asks for work experience"
    if job.qualification and cfg.get("exclude_professional_qualifications", True):
        return "asks for a professional qualification"
    sponsorship_problem = "no sponsorship" if job.sponsorship == "No" else \
        sponsorship_rule(job, cfg.get("sponsorship_filter", "posting_or_employer"), registers)
    job.visa_route = ""
    if sponsorship_problem and graduate_visa_ok(job, cfg):
        # You can already work here on your Graduate visa: kept, marked, and listed after sponsors.
        job.visa_route = GRADUATE_VISA_ONLY
        sponsorship_problem = None
    if sponsorship_problem:
        return sponsorship_problem
    if job.sponsorship_evidence == "posting closed":
        return "posting closed"
    cutoff = date.today() - timedelta(days=cfg["max_age_days"])
    if (job.posted or date.fromisoformat(job.first_seen[:10])) < cutoff:
        return "older than the age limit"
    return None


GRADUATE_VISA_ONLY = "Graduate visa only (no sponsorship offered)"
# Postings no visa makes you eligible for: nationality, citizenship or security clearance.
_NATIONALS_ONLY = re.compile(r"citizen|nationals?\b|nationality|security clearance|\bsc clearance|\bdv\b|"
                             r"vetting|resident for|residency requirement", re.I)


def graduate_visa_ok(job: Job, cfg: dict) -> bool:
    """A job in a country where you hold a visa that lets you work without sponsorship
    (config.yaml: work_visa_countries, e.g. the UK Graduate visa), unless the posting is
    limited to nationals or needs security clearance."""
    countries = cfg.get("work_visa_countries") or []
    if not countries or filters.country_of_job(job.location) not in countries:
        return False
    return not _NATIONALS_ONLY.search(job.sponsorship_evidence or "")


def sponsorship_rule(job: Job, mode: str, registers: SponsorRegisters) -> str | None:
    """posting_or_employer: the posting offers sponsorship, or the employer is on the sponsor
    list of the job's country (UK / US / Netherlands). In countries without a public list,
    an employer on any of the three lists counts.
    posting_only: the posting itself must offer sponsorship.
    lenient: only postings that rule sponsorship out are dropped (handled before this)."""
    if mode == "lenient" or job.sponsorship == "Yes":
        return None
    if mode == "posting_only":
        return "posting doesn't offer sponsorship"
    if not any(registers.loaded.values()):
        return None  # lists unavailable: don't drop everything
    here = country_of(job.location)
    if job.employer_sponsor.startswith("Yes"):
        return None
    if here and not registers.loaded.get(here):
        return None  # that country's list failed to download this week: don't drop its jobs
    if job.employer_sponsor and not here:
        return None  # e.g. Singapore: employer sponsors in the UK/US/NL
    return "employer not on a sponsor list"


def enrich_all(jobs: list[Job], budget_minutes: float = 10) -> None:
    """Reads descriptions: LinkedIn and Workday one at a time (they block fast readers), other sites
    in parallel. That reading stops after budget_minutes so the email isn't late; the rest are read next run."""
    deadline = time.monotonic() + budget_minutes * 60
    # Workday postings are read one at a time too: careers.py keeps Workday requests 15s apart.
    slow = [j for j in jobs if ("linkedin.com" in j.url or "myworkdayjobs.com" in j.url)
            and len(j.description or "") < 600]
    fast = [j for j in jobs if j not in slow]

    def one(job: Job) -> None:
        try:
            text = fetch_full_description(job)
            job.description = text  # kept for the Tailor CV links (see DESCRIPTIONS)
            enrich(job, text)
        except Exception as e:
            log.info("description for %s failed: %s", job.url, e)
            enrich(job, job.description or "")

    def run_slow() -> None:
        skipped = 0
        for i, job in enumerate(slow):
            if i >= MAX_DESCRIPTION_FETCHES or time.monotonic() > deadline:
                enrich(job, job.description or "")  # read on the next run
                job.sponsorship = "Not checked"
                skipped += 1
            else:
                one(job)
        if skipped:
            log.warning("LinkedIn/Workday descriptions: %d left for the next run (cap or time budget)", skipped)

    with ThreadPoolExecutor(max_workers=6) as pool:
        slow_done = pool.submit(run_slow)
        list(pool.map(one, fast))
        slow_done.result()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-email", action="store_true", help="write the Excel file but don't send it")
    parser.add_argument("--roles", help="comma-separated role ids to search (for testing)")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    logging.getLogger().addHandler(WARNINGS)
    WARNINGS.setFormatter(logging.Formatter("%(asctime)s %(name)s: %(message)s"))

    cfg = yaml.safe_load((ROOT / "config.yaml").read_text())
    roles = yaml.safe_load((ROOT / "roles.yaml").read_text())["roles"]
    if args.roles:
        wanted = set(args.roles.split(","))
        roles = [r for r in roles if r["id"] in wanted]

    now_utc = datetime.now(timezone.utc)
    slot = slot_number(cfg, now_utc)
    healer = Healer.load(HEALTH_STORE)
    # Hackathons come from other sites, so they are searched alongside the job sources.
    # So are startups' job boards.
    with ThreadPoolExecutor(max_workers=2) as pool:
        hack_future = pool.submit(find_hackathons, cfg)
        startup_future = pool.submit(find_startup_roles, cfg)
        raw, stats = scrape(cfg, roles, slot, healer)
        hacks, new_hacks, hack_store, hack_stats = hack_future.result()
        opps, new_opps, startup_store, startup_stats = startup_future.result()
    if not args.roles:  # a test run of a few roles always finds less than usual
        healer.check_sources(stats)
    if cfg.get("hackathons") and hacks is None:
        healer.record("problem", "Hackathons", "the hackathon search failed (see warnings in data/last_run.json)",
                      "sent the email without the Hackathons sheet")
    if cfg.get("startups") and opps is None:
        healer.record("problem", "Startups", "the startup search failed (see warnings in data/last_run.json)",
                      "sent the email without the Startups sheet")
    matcher = filters.RoleMatcher(roles)
    candidates = apply_filters(raw, cfg, matcher)
    log.info("%d raw results, %d after title/seniority/location/date filters", len(raw), len(candidates))

    store = load_store()
    now = datetime.now(timezone.utc).replace(tzinfo=None).isoformat(timespec="seconds")
    to_read = []
    for key, job in candidates.items():
        prev = store.get(key)
        if prev and prev.get("sponsorship") != "Not checked" and "description_checked" in prev \
                and not needs_reread(prev):
            # Seen before and already read: keep what we learned, but record any new source.
            prev["sources"] = sorted(set(prev.get("sources", [])) | set(job.sources))
            prev["apply_url"] = prev.get("apply_url") or job.apply_url
            prev["remote"] = bool(prev.get("remote")) or job.remote
            prev["government"] = prev.get("government") or job.government
            continue
        job.first_seen = prev["first_seen"] if prev else now
        to_read.append((key, job, bool(prev and prev.get("emailed"))))
    # Jobs saved by older versions that never had their description read.
    for key, rec in store.items():
        if ("description_checked" not in rec or needs_reread(rec)) and key not in candidates \
                and not rec.get("excluded"):
            to_read.append((key, Job.from_dict(rec), bool(rec.get("emailed"))))
    log.info("Reading %d job descriptions", len(to_read))
    enrich_all([job for _, job, _ in to_read], cfg.get("description_time_budget_minutes", 10))
    for i, (key, job, emailed) in enumerate(to_read):
        # A saved job re-read only for a newer check, whose page couldn't be read again this
        # time: keep what was learned before rather than losing it.
        prev = store.get(key)
        if prev and prev.get("description_checked") and not job.description_checked \
                and job.sponsorship_evidence != "posting closed":
            kept = Job.from_dict(prev)
            kept.qualification = prev.get("qualification")  # still unchecked: tried again next run
            kept.experience = prev.get("experience")
            kept.remote = kept.remote or job.remote
            kept.apply_url, kept.easy_apply = kept.apply_url or job.apply_url, job.easy_apply
            to_read[i] = (key, kept, emailed)
    log.info("LinkedIn apply links: %s", linkedin.APPLY_STATS)
    descriptions = load_descriptions()
    for key, job in list(candidates.items()) + [(k, j) for k, j, _ in to_read]:
        text = _clean_description(job.description)
        if len(text) > len(descriptions.get(key, "")):
            descriptions[key] = text
    for key, job, emailed in to_read:
        store[key] = {**job.to_dict(), "excluded": None, "emailed": emailed}

    registers = SponsorRegisters()
    if not registers.uk_cos:  # figures of people sponsored in the UK (Home Office FOI): downloaded once
        healer.guard("UK sponsorship figures", sponsor_registers.update_uk_cos, None,
                     "the UK people-sponsored column is empty this run. Fix: save the FOI workbook in data/foi/ "
                     "(see UK_COS_SOURCES in jobscraper/sponsor_registers.py)")
        registers = SponsorRegisters()
    # First run, a list that failed to download last time, or lists saved before licence
    # details and H-1B counts were kept.
    if not all(registers.loaded.values()) or not registers.details.get("UK") or not registers.details.get("US"):
        healer.guard("Sponsor lists", sponsor_registers.update, None,
                     "used the lists already saved; a country whose list is missing doesn't drop its jobs")
        registers = SponsorRegisters()
        missing = [c for c, ok in registers.loaded.items() if not ok]
        if missing:
            healer.record("problem", "Sponsor lists", f"no list loaded for {', '.join(missing)}",
                          "jobs there are not dropped for sponsorship; the download is retried next run")
    log.info("Sponsor lists loaded: %s", {c: len(v) for c, v in registers.lists.items()})
    current = []
    dropped: dict[str, int] = {}
    for key, rec in store.items():
        job = Job.from_dict(rec)
        job.target_firm = institutions.match(job.company)
        job.recruiter = filters.is_recruiter(job.company)
        job.employer_sponsor = registers.status(job.company, job.location)
        _sponsor_record(job, registers)
        reason = rule_broken(job, cfg, matcher, registers)
        rec["excluded"] = reason
        if reason:
            dropped[reason] = dropped.get(reason, 0) + 1
        else:
            job.description = descriptions.get(key, "")
            current.append(job)
    log.info("Dropped from the saved list: %s", dropped)
    # Only listings no earlier email or Excel file showed: one copy of each (the most complete),
    # checked against every listing shown before (data/seen_listings.json, see dedup.py).
    seen = dedup.SeenStore()
    if not len(seen):
        for rec in store.values():  # first run with the seen-listings file: start from what was emailed
            if rec.get("emailed"):
                seen.add(Job.from_dict(rec), "job", rec.get("first_seen", ""))
    current = dedup.collapse(current)
    current = [j for j in current if not store[j.key].get("emailed")]
    current, repeats = dedup.only_new(current, seen)
    dropped["already shown in an earlier run"] = repeats
    log.info("%d new unique jobs; %d were duplicates of listings shown before", len(current), repeats)
    new_keys = {j.key for j in current}
    for job in current:
        job.country_rank, job.country = filters.country_focus(job.location, cfg.get("country_focus"))
    # The UK first, then the other countries in config.yaml's country_focus, then the rest.
    current.sort(key=lambda j: (
        j.key not in new_keys, j.country_rank, bool(j.visa_route), j.recruiter, j.sponsorship != "Yes",
        not j.employer_sponsor.startswith("Yes"), j.tier, -(j.posted or date.min).toordinal(),
    ))

    if hacks is not None:
        hacks = [h for h in hacks if h.key in new_hacks]
    if opps is not None:
        opps = [o for o in dedup.collapse(opps, "startup") if o.key in new_opps]
        opps, startup_repeats = dedup.only_new(opps, seen, "startup")
        # Startup roles already shown (as a startup role or as a job on another site) are left out.
        new_opps = {o.key for o in opps}
    for o in opps or []:
        o.employer_sponsor = registers.status(o.company, o.location)
        _sponsor_record(o, registers)

    stamp = datetime.now(timezone.utc).replace(tzinfo=None).strftime("%Y-%m-%d_%H%M")
    path = write_workbook(current, new_keys, stats, ROOT / "out" / f"quant_jobs_{stamp}.xlsx",
                          hacks, new_hacks, opps, new_opps, repeats, history=seen.listings)
    log.info("Wrote %s: %d jobs, %d new", path, len(current), len(new_keys))

    emailed = False
    if not args.no_email:
        sender = os.environ["GMAIL_USER"]
        to = os.environ.get("MAIL_TO") or sender
        msg = build_email(current, new_keys, stats, path, sender, to, cfg["max_age_days"], hacks, new_hacks,
                          opps, new_opps, health_html=healer.email_section())
        emailed = healer.send_email(lambda: send(msg))
        if emailed:
            log.info("Emailed %s", to)
            (ROOT / "data" / "last_email_utc").write_text(datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") + "\n")
            for key in new_keys:
                store[key]["emailed"] = True
            # Remember everything this email showed, so no later run shows it again.
            for job in current:
                seen.add(job, "job", now)
            for o in opps or []:
                seen.add(o, "startup", now)
            seen.save()
    save_store(store)
    save_descriptions({j.key: descriptions[j.key] for j in current if descriptions.get(j.key)})
    if hack_store is not None and emailed:
        # Like jobs, a dry run doesn't use up "NEW": the next email still marks them new.
        HACKATHON_STORE.write_text(json.dumps(hack_store, indent=1, sort_keys=True))
    if startup_store is not None and emailed:
        STARTUP_STORE.write_text(json.dumps(startup_store, indent=1, sort_keys=True))
    dropped["sponsor lists loaded"] = {c: len(v) for c, v in registers.lists.items()}
    write_report(stats, len(raw), len(candidates), current, new_keys, slot, dropped,
                 {"sources": hack_stats, "listed": len(hacks or []), "new": len(new_hacks)},
                 {**startup_stats, "listed": len(opps or []), "new": len(new_opps)})
    healer.save(stats, {"raw_results": len(raw), "jobs_in_email": len(current), "new_jobs": len(new_keys),
                        "emailed": emailed if not args.no_email else "dry run"})
    if not args.no_email and not emailed:
        raise SystemExit("The email could not be sent; see data/HEALTH.md. The next run sends these jobs.")


def _sponsor_record(job, registers: SponsorRegisters) -> None:
    """How many people the employer has sponsored, where a government source publishes it."""
    rec = registers.record(job.company)
    job.uk_licence = rec["uk"]
    job.uk_sponsored = rec["uk_cos"]
    job.us_h1b = rec["us"]
    job.sponsor_summary = registers.summary(job.company, job.location)
    job.uk_town = rec["uk_town"]
    job.uk_latest = rec["uk_latest"]


class _WarningBuffer(logging.Handler):
    def __init__(self) -> None:
        super().__init__(logging.WARNING)
        self.lines: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        if len(self.lines) < 200:
            self.lines.append(self.format(record))


WARNINGS = _WarningBuffer()


def find_hackathons(cfg: dict) -> tuple[list | None, set[str], dict | None, dict]:
    """(hackathons to list, keys new since the last email, store to save, stats). Never raises:
    a failure here leaves the Hackathons sheet out but still sends the jobs."""
    hstats: dict = {}
    if not cfg.get("hackathons"):
        return None, set(), None, hstats
    try:
        store = json.loads(HACKATHON_STORE.read_text()) if HACKATHON_STORE.exists() else {}
        manual_file = ROOT / "hackathons.yaml"
        manual = (yaml.safe_load(manual_file.read_text()) or {}).get("hackathons", []) if manual_file.exists() else []
        cache = store.setdefault("cache", {})
        found = hackathons.collect(cfg, hstats, cache, manual)
        now = datetime.now(timezone.utc).replace(tzinfo=None).isoformat(timespec="seconds")
        seen = store.setdefault("first_seen", {})
        new = hackathons.mark_first_seen(found, seen, now)
        # Forget pages and hackathons not seen for a while, so the file doesn't grow forever.
        cutoff = (date.today() - timedelta(days=KEEP_STORE_DAYS * 3)).isoformat()
        for src in cache.values():
            for url in [u for u, rec in src.items() if rec.get("checked", "") < cutoff]:
                del src[url]
        listed = {h.key for h in found}
        for key in [k for k, t in seen.items() if t < cutoff and k not in listed]:
            del seen[key]
        return found, new, store, hstats
    except Exception as e:
        log.warning("Hackathons failed: %s", e)
        return None, set(), None, hstats


def find_startup_roles(cfg: dict) -> tuple[list | None, set[str], dict | None, dict]:
    """(startup roles to list, keys new since the last email, store to save, stats). Never raises:
    a failure here leaves the Startups sheet out but still sends the jobs."""
    sstats: dict = {}
    if not cfg.get("startups"):
        return None, set(), None, sstats
    try:
        store = json.loads(STARTUP_STORE.read_text()) if STARTUP_STORE.exists() else {}
        listed_file = ROOT / "startups.yaml"
        lists = (yaml.safe_load(listed_file.read_text()) or {}) if listed_file.exists() else {}
        listed = [{**s, "type": "Startup"} for s in lists.get("startups") or []] + \
                 [{**s, "type": "Boutique"} for s in lists.get("boutiques") or []]
        found = startups.collect(cfg, sstats, store, listed)
        now = datetime.now(timezone.utc).replace(tzinfo=None).isoformat(timespec="seconds")
        new = startups.mark_first_seen(found, store.setdefault("first_seen", {}), now)
        startups.forget_old(store, {o.key for o in found}, KEEP_STORE_DAYS * 3)
        return found, new, store, sstats
    except Exception as e:
        log.warning("Startups failed: %s", e)
        return None, set(), None, sstats


def write_report(stats, raw_count, candidate_count, current, new_keys, slot, dropped, hackathon_report=None,
                 startup_report=None) -> None:
    """data/last_run.json: what the last run found, readable without the Actions logs."""
    report = {
        "finished_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "rotation_slot": slot,
        "sources": stats,
        "raw_results": raw_count,
        "after_filters": candidate_count,
        "jobs_in_email": len(current),
        "new_jobs": len(new_keys),
        "descriptions_read": sum(j.description_checked for j in current),
        "posted_by_recruiters": sum(j.recruiter for j in current),
        "saved_jobs_dropped_by_rule": dropped,
        "hackathons": hackathon_report or {},
        "startups": startup_report or {},
        "warnings": WARNINGS.lines,
    }
    (ROOT / "data" / "last_run.json").write_text(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
