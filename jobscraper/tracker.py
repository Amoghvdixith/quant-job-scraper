"""C7: an application tracker, so you know what you applied to, when, and what happened next.

Applications are kept in data/applications.json. Log one in either of two ways:

  * On GitHub (works from the phone app): Actions -> "Log an application" -> Run workflow, paste the
    job link and pick the stage (Applied, Followed up, Interview, Rejected, Offer, Withdrawn).
  * On your computer:
        python -m jobscraper.tracker add "<job link>" --stage Applied --note "Referred by X"
        python -m jobscraper.tracker list
        python -m jobscraper.tracker summary

The digest then:
  * marks any new job you already applied to (same posting id, or same title at the same employer),
  * lists your applications on an "Applications" sheet, with the next action and its date,
  * adds a weekly summary by role category and source on Mondays, so you can see which roles and
    sites lead to interviews.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

from .util import load_json, save_json, utc_today

ROOT = Path(__file__).resolve().parent.parent
FILE = ROOT / "data" / "applications.json"
JOBS = ROOT / "data" / "jobs.json"
STAGES = ["Applied", "Followed up", "Assessment", "Interview", "Offer", "Rejected", "Withdrawn"]
# Days after which the next action is suggested when you don't give one.
FOLLOW_UP_DAYS = {"Applied": 10, "Followed up": 10, "Assessment": 5, "Interview": 5}

_REQ_PATTERNS = [
    r"myworkdayjobs\.com/.+_((?:JR|R|REQ)?-?\d{3,}(?:-\d+)?)(?:[/?#]|$)",   # Workday: ..._R0123456
    r"linkedin\.com/jobs/view/(?:[^/]*-)?(\d{6,})",
    r"greenhouse\.io/.+/jobs/(\d+)", r"[?&]gh_jid=(\d+)",
    r"lever\.co/[^/]+/([0-9a-f]{8}-[0-9a-f-]{27})",
    r"smartrecruiters\.com/[^/]+/(\d{6,})",
    r"ashbyhq\.com/[^/]+/([0-9a-f]{8}-[0-9a-f-]{27})",
    r"oraclecloud\.com/.+/job/(\d+)",
    r"efinancialcareers\.[a-z.]+/.*?(?:jobs-|id)(\d{6,})",
    r"jobs\.nhs\.uk/.+/jobadvert/([A-Z0-9-]+)",
    r"reed\.co\.uk/jobs/.+/(\d{6,})",
]


def requisition_id(url: str) -> str:
    """The site's own id for a posting ("R0123456", a LinkedIn job number...), or ""."""
    for p in _REQ_PATTERNS:
        m = re.search(p, url or "", re.I)
        if m:
            return m.group(1).upper()
    return ""


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()


def load(path: Path | None = None) -> list[dict]:
    return (load_json(path or FILE, {}) or {}).get("applications", [])


def save(apps: list[dict], path: Path | None = None) -> None:
    save_json(path or FILE, {"note": "Your job applications (see jobscraper/tracker.py). Edit with "
                                     "'python -m jobscraper.tracker' or the 'Log an application' workflow.",
                             "applications": apps})


def _find_job(url: str, jobs: dict) -> dict:
    rid = requisition_id(url)
    for rec in jobs.values():
        if url and url in (rec.get("url"), rec.get("apply_url")):
            return rec
    if rid:
        for rec in jobs.values():
            if rid in (requisition_id(rec.get("url", "")), requisition_id(rec.get("apply_url", ""))):
                return rec
    return {}


def add(url: str, stage: str = "Applied", note: str = "", next_action: str = "", next_date: str = "",
        title: str = "", company: str = "", today: date | None = None, path: Path | None = None,
        jobs: dict | None = None) -> dict:
    """Adds an application, or moves an existing one (same link or posting id) to a new stage."""
    if stage not in STAGES:
        raise ValueError(f"stage must be one of {', '.join(STAGES)}")
    today = today or utc_today()
    apps = load(path)
    rid = requisition_id(url)
    app = next((a for a in apps if (url and a.get("url") == url) or (rid and a.get("req_id") == rid)), None)
    if app is None:
        if jobs is None:
            jobs = load_json(JOBS, {}) or {}
        rec = _find_job(url, jobs)
        app = {"url": url, "req_id": rid, "title": title or rec.get("title", ""),
               "company": company or rec.get("company", ""), "location": rec.get("location", ""),
               "category": rec.get("category", ""), "source": (rec.get("sources") or [rec.get("source", "")])[0] if rec else "",
               "applied_on": today.isoformat(), "history": []}
        apps.append(app)
    app["stage"] = stage
    app["updated"] = today.isoformat()
    app["history"] = app.get("history", []) + [{"stage": stage, "date": today.isoformat(), **({"note": note} if note else {})}]
    if note:
        app["note"] = note
    if next_action or stage in FOLLOW_UP_DAYS:
        from datetime import timedelta
        app["next_action"] = next_action or ("Follow up" if stage in ("Applied", "Followed up") else "Prepare")
        app["next_action_date"] = next_date or (today + timedelta(days=FOLLOW_UP_DAYS.get(stage, 7))).isoformat()
    else:
        app.pop("next_action", None)
        app.pop("next_action_date", None)
    save(apps, path)
    return app


def applied_stage(job, apps: list[dict]) -> str:
    """Your stage for this job if you already applied to it (same posting id or link, or the same
    title at the same employer), else ""."""
    rid = job.requisition_id
    title, company = _norm(job.title), _norm(job.company)
    for a in apps:
        if (rid and a.get("req_id") == rid) or a.get("url") in (job.url, job.apply_url) \
                or (title and title == _norm(a.get("title", "")) and company and company == _norm(a.get("company", ""))):
            return a.get("stage", "Applied")
    return ""


def due_actions(apps: list[dict], today: date | None = None) -> list[dict]:
    """Applications whose next action is due today or overdue."""
    today = (today or utc_today()).isoformat()
    return sorted([a for a in apps if a.get("next_action_date") and a["next_action_date"] <= today],
                  key=lambda a: a["next_action_date"])


def summary(apps: list[dict]) -> dict:
    """Counts by stage, and applications and interviews by role category and by source."""
    out = {"by_stage": {}, "by_category": {}, "by_source": {}}
    for a in apps:
        stage = a.get("stage", "Applied")
        out["by_stage"][stage] = out["by_stage"].get(stage, 0) + 1
        reached = {h["stage"] for h in a.get("history", [])} | {stage}
        interview = bool(reached & {"Interview", "Offer", "Assessment"})
        for field, key in (("by_category", a.get("category") or "Other"), ("by_source", a.get("source") or "Other")):
            row = out[field].setdefault(key, {"applied": 0, "interviews": 0})
            row["applied"] += 1
            row["interviews"] += interview
    return out


def summary_html(apps: list[dict], today: date | None = None) -> str:
    """Short HTML for the email: actions due, and on Mondays a weekly summary."""
    import html
    if not apps:
        return ""
    today = today or utc_today()
    parts = []
    due = due_actions(apps, today)
    if due:
        items = "".join(f"<li>{html.escape(a.get('next_action', ''))}: {html.escape(a.get('title', ''))} at "
                        f"{html.escape(a.get('company', ''))} (due {a['next_action_date']})</li>" for a in due[:10])
        parts.append(f"<p><b>Application actions due</b></p><ul>{items}</ul>")
    if today.weekday() == 0:
        s = summary(apps)
        stages = ", ".join(f"{k} {v}" for k, v in sorted(s["by_stage"].items()))
        rows = "".join(f"<tr><td>{html.escape(k)}</td><td>{v['applied']}</td><td>{v['interviews']}</td></tr>"
                       for k, v in sorted(s["by_category"].items(), key=lambda x: -x[1]["applied"]))
        src = "".join(f"<tr><td>{html.escape(k)}</td><td>{v['applied']}</td><td>{v['interviews']}</td></tr>"
                      for k, v in sorted(s["by_source"].items(), key=lambda x: -x[1]["applied"]))
        parts.append(f"<p><b>Weekly application summary</b>: {len(apps)} in all ({html.escape(stages)}).</p>"
                     f"<table border='1' cellpadding='3' style='border-collapse:collapse;font-size:12px'>"
                     f"<tr><th>Role category</th><th>Applied</th><th>Reached interview</th></tr>{rows}</table>"
                     f"<table border='1' cellpadding='3' style='border-collapse:collapse;font-size:12px;margin-top:6px'>"
                     f"<tr><th>Source</th><th>Applied</th><th>Reached interview</th></tr>{src}</table>")
    return "".join(parts)


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="python -m jobscraper.tracker", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add", help="log an application or move it to a new stage")
    a.add_argument("url")
    a.add_argument("--stage", default="Applied", choices=STAGES)
    a.add_argument("--note", default="")
    a.add_argument("--next", dest="next_action", default="")
    a.add_argument("--next-date", default="")
    a.add_argument("--title", default="")
    a.add_argument("--company", default="")
    sub.add_parser("list", help="show your applications")
    sub.add_parser("summary", help="counts by stage, role category and source")
    args = p.parse_args(argv)
    if args.cmd == "add":
        app = add(args.url, args.stage, args.note, args.next_action, args.next_date, args.title, args.company)
        print(f"{app['stage']}: {app.get('title') or app['url']} at {app.get('company', '?')}")
    elif args.cmd == "list":
        for app in load():
            print(f"{app.get('updated', '')}  {app.get('stage', ''):<11}  {app.get('title', '')} | {app.get('company', '')}"
                  f"  next: {app.get('next_action', '-')} {app.get('next_action_date', '')}")
    else:
        json.dump(summary(load()), sys.stdout, indent=1)
        print()


if __name__ == "__main__":
    main()
