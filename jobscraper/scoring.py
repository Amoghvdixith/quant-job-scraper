"""C6: a 0-100 score for every job, so the best ones come first.

    score = 30 * role fit          Tier 1 role = 1.0, finance graduate scheme = 0.9, Tier 2 = 0.6,
                                   other graduate scheme at a target firm = 0.5,
                                   internship or the broad "Risk Analyst" match = 0.3
          + 20 * sponsor strength  UK sponsor with 100+ people a year = 1.0, 5-99 = 0.6, 1-4 = 0.2;
                                   the ad offers sponsorship = 0.8, "may" = 0.5; Graduate visa only = 0.1
          + 15 * salary            at or above the Skilled Worker minimum = 1.0, not stated = 0.5, below = 0
          + 15 * freshness         1.0 on the day it was posted, falling to 0 at max_age_days
          + 10 * direct apply      employer's own site = 1.0, via LinkedIn to the employer = 0.8,
                                   other job boards = 0.6, LinkedIn Easy Apply = 0.4, agency = 0.3 (C9)
          + 10 * CV match          share of your CV skills (config.yaml: cv_skills) the ad names

The weights are in config.yaml (score_weights), so you can tune them without changing code.
"""
from __future__ import annotations

import re
from datetime import date

from .models import Job
from .util import utc_today

DEFAULT_WEIGHTS = {"role_fit": 30, "sponsor": 20, "salary": 15, "freshness": 15, "direct_apply": 10, "cv_match": 10}
# Keywords that match almost any risk title: a match on one of these alone is a loose match.
LOOSE_KEYWORDS = {"Risk Analyst", "Risk Consultant", "Risk Advisory Analyst"}


def role_fit(job: Job, matched_keyword: str = "") -> float:
    if job.internship or matched_keyword in LOOSE_KEYWORDS:
        return 0.3
    if job.graduate_scheme:
        from .filters import _GRAD_FINANCE
        # A finance-area scheme fits well; a scheme kept only because the firm is on your list less so.
        return 0.9 if _GRAD_FINANCE.search(job.title or "") else 0.5
    return 1.0 if job.tier == 1 else 0.6


def sponsor_strength(job: Job) -> float:
    if job.job_board:
        return 0.1
    if job.visa_route:  # Graduate visa only: fine now, but ends with the visa (C3)
        return 0.1
    best = 0.0
    if job.sponsorship == "Yes":
        best = 0.8
    elif job.sponsorship == "Maybe":
        best = 0.5
    n = job.uk_latest
    if n is not None and job.employer_sponsor.startswith("Yes (UK"):
        best = max(best, 1.0 if n >= 100 else 0.6 if n >= 5 else 0.2)   # -1 means 1 to 4
    elif job.employer_sponsor.startswith("Yes"):
        best = max(best, 0.6)
    elif job.sponsor_note.startswith("Sponsor unknown"):
        best = max(best, 0.2)
    return best


def salary_ok(job: Job, floor: int | None) -> float:
    if job.salary_min is None or not floor:
        return 0.5
    return 1.0 if job.salary_min >= floor else 0.0


def freshness(job: Job, max_age_days: int, today: date | None = None) -> float:
    today = today or utc_today()
    posted = job.posted or (date.fromisoformat(job.first_seen[:10]) if job.first_seen else today)
    days = max(0, (today - posted).days)
    return max(0.0, 1.0 - days / max(1, max_age_days))


def direct_apply(job: Job) -> float:
    if job.recruiter:
        return 0.3
    route = job.apply_on
    if route == "Employer website":
        return 1.0
    if route == "Employer website (via LinkedIn)":
        return 0.8
    if route == "LinkedIn Easy Apply":
        return 0.4
    return 0.6


def cv_match(description: str, skills: list[str]) -> float:
    """Share of your CV skills named in the ad, counting up to 8 (an ad rarely names more)."""
    if not skills or not description:
        return 0.0
    text = description.lower()
    hits = sum(1 for s in skills if re.search(rf"(?<![a-z0-9]){re.escape(s.lower())}(?![a-z0-9])", text))
    return min(1.0, hits / min(8, len(skills)))


def score(job: Job, cfg: dict, matched_keyword: str = "", today: date | None = None) -> int:
    """Sets job.score (0-100) and job.score_parts, and returns the score."""
    w = {**DEFAULT_WEIGHTS, **(cfg.get("score_weights") or {})}
    parts = {
        "role_fit": role_fit(job, matched_keyword),
        "sponsor": sponsor_strength(job),
        "salary": salary_ok(job, cfg.get("skilled_worker_new_entrant_min")),
        "freshness": freshness(job, cfg.get("max_age_days", 5), today),
        "direct_apply": direct_apply(job),
        "cv_match": cv_match(job.description, cfg.get("cv_skills") or []),
    }
    total = sum(w[k] * v for k, v in parts.items())
    top = sum(w.values()) or 100
    job.score = round(100 * total / top)
    job.score_parts = ", ".join(f"{k.replace('_', ' ')} {v:.1f}" for k, v in parts.items())
    return job.score
