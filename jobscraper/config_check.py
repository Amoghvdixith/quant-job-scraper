"""D11: checks config.yaml when a run starts. A misspelt setting used to be ignored silently (the
default was used instead); now the run stops with a message that names it."""
from __future__ import annotations

import difflib
from datetime import date

_NUM = (int, float)
# Every top-level setting and the type(s) it may have.
SETTINGS: dict[str, tuple] = {
    "max_age_days": (int,), "sources": (list,), "country_focus": (dict,),
    "linkedin_locations": (list,), "linkedin_priority_locations": (list,), "linkedin_priority_locations_per_run": (int,),
    "linkedin_rotating_locations": (list,), "linkedin_locations_per_run": (int,), "linkedin_rotating_max_age_days": (int,),
    "source_time_budget_minutes": _NUM, "description_time_budget_minutes": _NUM, "linkedin_remote_search": (bool,),
    "linkedin_target_firms_per_run": (int,), "linkedin_workday_firms_per_run": (int,), "linkedin_target_firm_pages": (int,),
    "linkedin_experience_levels": (list,), "linkedin_max_pages": (int,), "google_results_per_search": (int,),
    "indeed_fixed_countries": (list,), "indeed_priority_countries": (list,), "indeed_countries": (list,),
    "indeed_countries_per_run": (int,), "indeed_results_per_search": (int,), "indeed_results_per_search_uk": (int,),
    "efc_max_pages": (int,), "excluded_locations": (list,), "senior_title_words": (list,),
    "max_years_experience": (int,), "experience_filter": (str,), "exclude_professional_qualifications": (bool,),
    "sponsorship_filter": (str,), "work_visa_countries": (list,), "email_times": (list,), "email_timezone": (str,),
    "run_lead_minutes": (int,), "government": (dict,), "hackathons": (dict,), "startups": (dict,),
    # Added with the 1 Jan 2027 fixes
    "first_student_intake_year": (int, type(None)), "graduate_scheme_max_age_days": (int,),
    "hold_unread_ads": (bool,), "exclude_language_requirements": (bool,), "languages_spoken": (list,),
    "skilled_worker_new_entrant_min": (int, type(None)), "skilled_worker_general_min": (int, type(None)),
    "graduate_visa_ends": (str, date, type(None)), "graduate_visa_stop_months_before": (int,),
    "score_weights": (dict,), "cv_skills": (list,), "canary_checks": (bool,), "alumni_school": (str,),
    "reed": (dict,), "internships_need_graduate_wording": (bool,),
}
CHOICES = {"experience_filter": {"any", "years_only"},
           "sponsorship_filter": {"posting_or_employer", "posting_only", "lenient"}}
REQUIRED = ["max_age_days", "sources", "excluded_locations", "senior_title_words", "max_years_experience",
            "email_times"]
KNOWN_SOURCES = {"linkedin", "efinancialcareers", "indeed", "careers", "government", "google", "reed"}


def problems(cfg: dict) -> list[str]:
    out = []
    for key, value in cfg.items():
        if key not in SETTINGS:
            near = difflib.get_close_matches(key, SETTINGS, n=1)
            out.append(f"unknown setting '{key}'" + (f" (did you mean '{near[0]}'?)" if near else ""))
        elif not isinstance(value, SETTINGS[key]) or (isinstance(value, bool) and bool not in SETTINGS[key]):
            out.append(f"'{key}' should be {' or '.join(t.__name__ for t in SETTINGS[key])}, not {type(value).__name__}")
    for key in REQUIRED:
        if key not in cfg:
            out.append(f"missing setting '{key}'")
    for key, allowed in CHOICES.items():
        if key in cfg and cfg[key] not in allowed:
            out.append(f"'{key}' must be one of {', '.join(sorted(allowed))}")
    for src in cfg.get("sources") or []:
        if src not in KNOWN_SOURCES:
            out.append(f"unknown source '{src}' in sources")
    return out


def check_config(cfg: dict) -> None:
    found = problems(cfg)
    if found:
        raise SystemExit("config.yaml has problems:\n  - " + "\n  - ".join(found))
