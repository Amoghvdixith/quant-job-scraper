"""The rules every saved job must pass to be emailed, and what is learned from its job ad.

Split out of main.py (D11) so each rule can be tested on its own. main.py re-exports these names.
"""
from __future__ import annotations

import re
from datetime import date, timedelta

from . import filters
from .models import Job
from .sources import linkedin
from .sponsor_registers import SponsorRegisters, country_of
from .util import utc_today

GRADUATE_VISA_ONLY = "Graduate visa only (no sponsorship offered)"
# A3: an ad that still can't be read after this many runs is given up on (and counted), so it
# doesn't wait in the store forever.
MAX_READ_ATTEMPTS = 3
AD_NOT_READ = "ad not read yet"
AD_UNREADABLE = "ad could not be read"
# Postings no visa makes you eligible for: nationality, citizenship or security clearance.
_NATIONALS_ONLY = re.compile(r"citizen|nationals?\b|nationality|security clearance|\bsc clearance|\bdv\b|"
                             r"vetting|resident for|residency requirement", re.I)
# Countries with a public sponsor register the scraper reads (sponsor_registers.py).
_REGISTER_COUNTRIES = {"UK": "United Kingdom", "US": "United States", "NL": "Netherlands"}


def enrich(job: Job, text: str, cfg: dict | None = None) -> None:
    """Fills in what we learn from the description."""
    cfg = cfg or {}
    job.description_checked = len(text) >= 200
    job.years_required = filters.years_required(text)
    job.experience = filters.experience_asked(text) if job.description_checked else None
    job.experience_preferred = filters.experience_preferred(text) if job.description_checked else ""
    job.qualification = filters.qualification_asked(text, job.title) if job.description_checked \
        else filters.qualification_asked("", job.title) or None
    job.qualification_note = filters.qualification_note(text) if job.description_checked else ""
    job.sponsorship, job.sponsorship_evidence = filters.sponsorship(text) if text else ("Not checked", "")
    job.students_only = filters.ad_students_only(text) if job.description_checked else ""
    job.graduates_welcome = filters.graduates_welcome(text) if job.description_checked else None
    job.salary_min = filters.salary_gbp(text)
    job.language = filters.language_required(text, job.title, cfg.get("languages_spoken"))
    job.language_note = filters.language_flag(job.title)
    closes = filters.closing_date(text)
    job.closing_date = closes.isoformat() if closes else ""
    if text.startswith(linkedin.CLOSED_MARKER):
        job.sponsorship_evidence = "posting closed"


def needs_reread(rec: dict) -> bool:
    """Saved jobs whose page has to be read once more: LinkedIn jobs saved before apply links
    were collected, jobs saved before the qualification and experience checks, and jobs whose ad
    couldn't be read yet (A3, up to MAX_READ_ATTEMPTS runs). A closed posting is never read again."""
    if rec.get("sponsorship_evidence") == "posting closed":
        return False
    if "linkedin.com" in rec.get("url", "") and not rec.get("apply_url") and rec.get("easy_apply") is None:
        return True
    if rec.get("excluded") == AD_NOT_READ and rec.get("read_attempts", 0) < MAX_READ_ATTEMPTS:
        return True
    return (rec.get("qualification") is None or rec.get("experience") is None) and not rec.get("excluded")


def job_age_problem(job: Job, cfg: dict, today: date | None = None) -> str | None:
    """Too old, or past its closing date. Graduate schemes are judged by their closing date when the
    ad gives one, and otherwise get graduate_scheme_max_age_days instead of max_age_days (C5)."""
    today = today or utc_today()
    if job.closing_date:
        try:
            closes = date.fromisoformat(job.closing_date)
        except ValueError:
            closes = None
        if closes and closes < today:
            return "closing date passed"
        if closes and job.graduate_scheme:
            return None
    days = cfg["max_age_days"]
    if job.graduate_scheme:
        days = max(days, cfg.get("graduate_scheme_max_age_days", days))
    first_seen = date.fromisoformat(job.first_seen[:10]) if job.first_seen else today
    if (job.posted or first_seen) < today - timedelta(days=days):
        return "older than the age limit"
    return None


def rule_broken(job: Job, cfg: dict, matcher: filters.RoleMatcher, registers: SponsorRegisters) -> str | None:
    """Every rule a job must pass to be emailed. Checked again on each run, so
    changes to config.yaml or roles.yaml also apply to jobs found earlier."""
    if not matcher.match(job.title, job.target_firm, job.government, "" if job.job_board else job.company):
        return "title doesn't match a target role"
    if filters.is_senior(job.title, cfg["senior_title_words"], job.target_firm) or \
            (job.government and filters.is_senior_government(job.title)):
        return "too senior"
    if filters.is_student_only(job.title, cfg.get("first_student_intake_year")):
        return "student-only programme"
    if filters.is_excluded_location(job.location, cfg["excluded_locations"]):
        return "excluded country"
    closed = job.sponsorship_evidence == "posting closed"
    if not job.description_checked and not closed and cfg.get("hold_unread_ads", True):
        # A3: without the ad, the experience, qualification and sponsorship rules can't run.
        # The job waits in the store and is read on a later run.
        return AD_UNREADABLE if job.read_attempts >= MAX_READ_ATTEMPTS else AD_NOT_READ
    if not job.language:  # jobs saved before the language check: the title can still say it
        job.language = filters.language_required("", job.title, cfg.get("languages_spoken"))
    if job.language and cfg.get("exclude_language_requirements", True):
        return "asks for a language you don't speak"
    if job.years_required is not None and job.years_required > cfg["max_years_experience"]:
        return f"asks for {job.years_required}+ years"
    if job.experience and cfg.get("experience_filter", "any") == "any":
        return "asks for work experience"
    if job.qualification and cfg.get("exclude_professional_qualifications", True):
        return "asks for a professional qualification"
    if job.students_only and (job.internship or not job.graduate_scheme):
        return "ad is for current students"
    if job.internship and not job.graduate_scheme and job.graduates_welcome is False \
            and cfg.get("internships_need_graduate_wording", True):
        return "internship doesn't say graduates can apply"
    job.sponsor_note = "Unknown (job board)" if job.job_board else ""
    sponsorship_problem = "no sponsorship" if job.sponsorship == "No" else \
        sponsorship_rule(job, cfg.get("sponsorship_filter", "posting_or_employer"), registers)
    job.visa_route = ""
    if sponsorship_problem and graduate_visa_ok(job, cfg):
        # You can already work here on your Graduate visa: kept, marked, and listed after sponsors.
        job.visa_route = GRADUATE_VISA_ONLY
        sponsorship_problem = None
    if sponsorship_problem:
        return sponsorship_problem
    if closed:
        return "posting closed"
    problem = job_age_problem(job, cfg)
    if problem:
        return problem
    salary_check(job, cfg)
    return None


def salary_check(job: Job, cfg: dict) -> None:
    """C2: a UK job paying under the Skilled Worker new-entrant minimum can't lead to sponsorship,
    even at a licensed sponsor. It's kept (your Graduate visa covers it) but flagged and ranked lower."""
    job.salary_note = ""
    floor = cfg.get("skilled_worker_new_entrant_min")
    if not floor or job.salary_min is None:
        return
    if filters.country_of_job(job.location) == "United Kingdom" and job.salary_min < floor:
        job.salary_note = f"Below Skilled Worker minimum (£{floor:,})"


def graduate_visa_ok(job: Job, cfg: dict, today: date | None = None) -> bool:
    """A job in a country where you hold a visa that lets you work without sponsorship
    (config.yaml: work_visa_countries, e.g. the UK Graduate visa), unless the posting is
    limited to nationals or needs security clearance, or the visa ends soon (C3:
    graduate_visa_ends and graduate_visa_stop_months_before)."""
    countries = cfg.get("work_visa_countries") or []
    if not countries or filters.country_of_job(job.location) not in countries:
        return False
    ends = cfg.get("graduate_visa_ends")
    if ends:
        ends = ends if isinstance(ends, date) else date.fromisoformat(str(ends))
        months = cfg.get("graduate_visa_stop_months_before", 3)
        if (today or utc_today()) > ends - timedelta(days=30 * months):
            return False
    return not _NATIONALS_ONLY.search(job.sponsorship_evidence or "")


def sponsorship_rule(job: Job, mode: str, registers: SponsorRegisters) -> str | None:
    """posting_or_employer: the posting offers sponsorship (or says it may), or the employer is on the
    sponsor list of the job's country (UK / US / Netherlands). In other countries, an employer on any
    of the three lists is kept but marked "Sponsor unknown" and ranked lower (A9).
    posting_only: the posting itself must offer sponsorship.
    lenient: only postings that rule sponsorship out are dropped (handled before this)."""
    if mode == "lenient" or job.sponsorship in ("Yes", "Maybe"):
        return None
    if mode == "posting_only":
        return "posting doesn't offer sponsorship"
    if job.job_board:
        return "employer unknown (job board)"  # the board's own licence says nothing about the employer
    if not any(registers.loaded.values()):
        return None  # lists unavailable: don't drop everything
    here = country_of(job.location)
    if job.employer_sponsor.startswith("Yes"):
        return None
    if here and not registers.loaded.get(here):
        return None  # that country's list failed to download this week: don't drop its jobs
    if job.employer_sponsor and not here:
        # e.g. Singapore or Spain: no public register we can check. A UK or US licence is a hint, not
        # evidence, so the job is kept but marked and ranked low.
        country = filters.country_of_job(job.location) or "this location"
        on = job.employer_sponsor.replace("Sponsors in ", "")
        job.sponsor_note = f"Sponsor unknown: no public register for {country} (licensed in {on})"
        return None
    return "employer not on a sponsor list"
