from __future__ import annotations

from datetime import date, datetime, timezone
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from .dedup import NO_NEW_MESSAGE
from .models import Job
from .util import utc_today

COLUMNS = [
    ("New", 7), ("Score", 7), ("Tier", 6), ("Category", 22), ("Matched Role", 30), ("Job Title", 45),
    ("Company", 28), ("On Your Target List", 22), ("Location", 30), ("Country Focus", 18), ("Work Type", 11), ("Posted", 11), ("Days Old", 9), ("Source", 18),
    ("Visa Sponsorship", 16), ("Employer On Sponsor List", 22),
    ("UK Sponsor Licence", 34), ("UK People Sponsored (CoS)", 46), ("US H-1B Approvals", 40), ("Years Exp. Asked", 15), ("Experience Preferred", 22), ("Qualification Asked", 16),
    ("Apply Link", 60), ("Apply On", 18), ("Job Listing", 12), ("Tailor CV", 12), ("Apply With Claude", 14), ("Posted By", 18), ("Description Checked", 12), ("Sponsorship Evidence", 60),
    ("Visa Route", 34),
    # 1 Jan 2027 fixes
    ("Salary From (GBP)", 12), ("Salary Note", 30), ("Closing Date", 12), ("Language Needed", 20),
    ("Qualification Note", 26), ("Sponsor Note", 44), ("Already Applied", 14), ("Find People", 12),
    ("Alumni At Firm", 12), ("Score Breakdown", 60),
]
ALUMNI_SCHOOL = ["university-of-birmingham"]
def _focus_label(job: Job) -> str:
    """'1 United Kingdom', '2 Germany'...: the group in config.yaml's country_focus (lower first)."""
    if job.country_rank < 9:
        return f"{job.country_rank} {job.country}"
    return job.country or ""


HEADER_FILL = PatternFill("solid", fgColor="1F3864")
NEW_FILL = PatternFill("solid", fgColor="E2EFDA")
YES_FILL = PatternFill("solid", fgColor="C6EFCE")
WARN_FILL = PatternFill("solid", fgColor="FFEB9C")


HACKATHON_COLUMNS = [
    ("New", 7), ("Hackathon", 45), ("Organiser", 26), ("Focus", 34), ("Quant Link", 28),
    ("Graduates Can Enter", 22), ("Eligibility (organiser's words)", 55), ("Dates / Deadline", 34),
    ("Deadline", 11), ("Days Left", 9), ("Format", 18), ("Prize", 30), ("Status", 26), ("Found On", 16),
    ("Link", 12),
]


STARTUP_COLUMNS = [
    ("New", 7), ("Role", 45), ("Firm", 24), ("Firm Type", 11), ("What They Do", 40), ("Stage", 14), ("HQ", 18),
    ("Area", 20), ("Location", 30), ("Work Type", 11), ("Graduate Fit", 24), ("Why (posting's words)", 50),
    ("Years Exp. Asked", 15), ("Visa Sponsorship", 16), ("Employer On Sponsor List", 22),
    ("UK Sponsor Licence", 34), ("UK People Sponsored (CoS)", 46), ("US H-1B Approvals", 40), ("Posted", 11),
    ("Days Old", 9), ("Found On", 16), ("Apply", 12), ("Tailor CV", 12),
]


def write_workbook(jobs: list[Job], new_keys: set[str], stats: dict, path: Path,
                   hackathons: list | None = None, new_hackathons: set[str] | None = None,
                   startups: list | None = None, new_startups: set[str] | None = None,
                   repeats: int | None = None, history: list | None = None,
                   applications: list | None = None, closing: list | None = None, store: dict | None = None,
                   alumni_school: str = "university-of-birmingham") -> Path:
    """Only new listings are passed in (main.py leaves out everything shown in an earlier run)."""
    wb = Workbook()
    _jobs_sheet(wb.active, "Jobs", jobs, new_keys)
    nothing_new = not jobs and not hackathons and not startups
    if not jobs:
        wb.active.append([NO_NEW_MESSAGE if nothing_new else "No new jobs this run."])
    _jobs_sheet(wb.create_sheet("Remote Jobs"), "Remote Jobs", [j for j in jobs if j.remote], new_keys)
    _jobs_sheet(wb.create_sheet("Graduate Schemes"), "Graduate Schemes", [j for j in jobs if j.graduate_scheme], new_keys)
    _jobs_sheet(wb.create_sheet("Internships"), "Internships", [j for j in jobs if j.internship], new_keys)
    _jobs_sheet(wb.create_sheet("Government Jobs"), "Government Jobs", [j for j in jobs if j.government], new_keys)
    if hackathons is not None:
        _hackathons_sheet(wb.create_sheet("Hackathons"), hackathons, new_hackathons or set())
    if startups is not None:
        _startups_sheet(wb.create_sheet("Startups & Boutiques"), startups, new_startups or set())
    _sponsor_finder_sheet(wb.create_sheet("Sponsor Finder"), jobs, new_keys, startups or [])
    if history is not None:
        _all_jobs_sheet(wb.create_sheet("All Jobs So Far"), jobs, new_keys, history)
    ALUMNI_SCHOOL[0] = alumni_school
    if closing:
        _jobs_sheet(wb.create_sheet("Closing Soon"), "Closing Soon", closing, set())
    if applications is not None:
        _applications_sheet(wb.create_sheet("Applications"), applications)
    _summary_sheet(wb, jobs, new_keys, stats, hackathons, startups, repeats)
    if store is not None:
        _agencies(wb["Run Summary"], store)
    if nothing_new:
        wb["Run Summary"].insert_rows(1)
        wb["Run Summary"]["A1"] = NO_NEW_MESSAGE
        wb["Run Summary"]["A1"].font = Font(bold=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    return path


def _jobs_sheet(ws, title: str, jobs: list[Job], new_keys: set[str]) -> None:
    ws.title = title
    ws.append([c for c, _ in COLUMNS])
    for i, (_, width) in enumerate(COLUMNS, 1):
        ws.column_dimensions[get_column_letter(i)].width = width
        cell = ws.cell(row=1, column=i)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(vertical="center", wrap_text=True)
    col = {name: i for i, (name, _) in enumerate(COLUMNS, 1)}
    today = utc_today()
    for job in jobs:
        is_new = job.key in new_keys
        ws.append([
            "NEW" if is_new else "",
            job.score or None,
            job.tier,
            job.category,
            job.role_title,
            job.title,
            job.company,
            job.target_firm,
            job.where,
            _focus_label(job),
            "Remote" if job.remote else "",
            job.posted,
            (today - job.posted).days if job.posted else None,
            ", ".join(job.sources or [job.source]),
            job.sponsorship,
            job.employer_sponsor or "Not found",
            job.uk_licence,
            job.uk_sponsored,
            job.us_h1b,
            job.years_required,
            job.experience_preferred,
            job.qualification or "",
            job.apply_link,
            job.apply_on,
            "View",
            "Tailor CV",
            "Apply with Claude",
            "Recruitment agency" if job.recruiter else "Employer",
            "Yes" if job.description_checked else "No",
            job.sponsorship_evidence,
            job.visa_route,
            job.salary_min,
            job.salary_note,
            job.closing_date,
            job.language or job.language_note,
            job.qualification_note,
            job.sponsor_note,
            job.applied,
            "People",
            "Alumni",
            job.score_parts,
        ])
        row = ws.max_row
        for name, url in (("Apply Link", job.apply_link), ("Job Listing", job.url), ("Tailor CV", job.tailor_link()),
                          ("Apply With Claude", job.assist_apply_link()), ("Find People", job.people_link),
                          ("Alumni At Firm", job.alumni_link(ALUMNI_SCHOOL[0]))):
            cell = ws.cell(row=row, column=col[name])
            cell.hyperlink = url
            cell.font = Font(color="0563C1", underline="single")
        ws.cell(row=row, column=col["Posted"]).number_format = "yyyy-mm-dd"
        if is_new:
            ws.cell(row=row, column=col["New"]).fill = NEW_FILL
        if job.sponsorship == "Yes":
            ws.cell(row=row, column=col["Visa Sponsorship"]).fill = YES_FILL
        if job.employer_sponsor:
            ws.cell(row=row, column=col["Employer On Sponsor List"]).fill = YES_FILL
        if job.target_firm:
            ws.cell(row=row, column=col["On Your Target List"]).fill = YES_FILL
        if job.salary_note:
            ws.cell(row=row, column=col["Salary Note"]).fill = WARN_FILL
        if job.applied:
            ws.cell(row=row, column=col["Already Applied"]).fill = WARN_FILL
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions


ALL_JOBS_COLUMNS = [("Status", 14), ("First Shown", 12), ("Job Title", 50), ("Company", 30), ("Location", 40),
                    ("Posted", 11), ("Link", 10)]


def _all_jobs_sheet(ws, jobs: list[Job], new_keys: set[str], history: list) -> None:
    """Every job any email has shown, plus this run's new ones, each once: the same title at
    the same company in one country appears once, with its other cities in Location."""
    from .dedup import Listing, collapse_listings
    ws.title = "All Jobs So Far"
    ws.append([c for c, _ in ALL_JOBS_COLUMNS])
    for i, (_, width) in enumerate(ALL_JOBS_COLUMNS, 1):
        ws.column_dimensions[get_column_letter(i)].width = width
        cell = ws.cell(row=1, column=i)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = HEADER_FILL
    now = datetime.now(timezone.utc).replace(tzinfo=None).isoformat(timespec="seconds")
    fresh = [Listing.of(j, "job", now) for j in jobs if j.key in new_keys]
    old = collapse_listings([h for h in history if h.kind == "job"])
    rows = [("NEW", r) for r in fresh] + [("Shown before", r) for r in
                                           sorted(old, key=lambda r: r.first_shown or "", reverse=True)]
    for status, r in rows:
        where = r.location
        if r.also_in:
            where += " (also " + ", ".join(dict.fromkeys(o.split(",")[0].strip() for o in r.also_in)) + ")"
        posted = None
        try:
            posted = date.fromisoformat(r.posted[:10]) if r.posted else None
        except ValueError:
            pass
        ws.append([status, (r.first_shown or "")[:10], r.title, r.company, where, posted, "View" if r.url else ""])
        row = ws.max_row
        ws.cell(row=row, column=6).number_format = "yyyy-mm-dd"
        if r.url:
            link = r.url if r.url.startswith("http") else "https://" + r.url
            ws.cell(row=row, column=7).hyperlink = link
            ws.cell(row=row, column=7).font = Font(color="0563C1", underline="single")
        if status == "NEW":
            ws.cell(row=row, column=1).fill = NEW_FILL
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions


def _hackathons_sheet(ws, hackathons: list, new_keys: set[str]) -> None:
    """Quant finance hackathons graduates can enter: a page of its own, not a job list."""
    ws.title = "Hackathons"
    ws.append([c for c, _ in HACKATHON_COLUMNS])
    for i, (_, width) in enumerate(HACKATHON_COLUMNS, 1):
        ws.column_dimensions[get_column_letter(i)].width = width
        cell = ws.cell(row=1, column=i)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(vertical="center", wrap_text=True)
    today = utc_today()
    for h in hackathons:
        is_new = h.key in new_keys
        ws.append([
            "NEW" if is_new else "", h.title, h.organiser, h.category, h.quant_link,
            h.eligibility, h.eligibility_text, h.dates, h.deadline,
            (h.deadline - today).days if h.deadline else None,
            h.format, h.prize, h.status, h.source, "Open",
        ])
        row = ws.max_row
        link = ws.cell(row=row, column=15)
        link.hyperlink = h.url
        link.font = Font(color="0563C1", underline="single")
        ws.cell(row=row, column=9).number_format = "yyyy-mm-dd"
        if is_new:
            ws.cell(row=row, column=1).fill = NEW_FILL
        if h.eligibility == "Open to graduates":
            ws.cell(row=row, column=6).fill = YES_FILL
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions


def _startups_sheet(ws, opps: list, new_keys: set[str]) -> None:
    """Open roles at quant and fintech startups and boutique firms that a recent graduate could get."""
    ws.title = "Startups & Boutiques"
    ws.append([c for c, _ in STARTUP_COLUMNS])
    for i, (_, width) in enumerate(STARTUP_COLUMNS, 1):
        ws.column_dimensions[get_column_letter(i)].width = width
        cell = ws.cell(row=1, column=i)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(vertical="center", wrap_text=True)
    col = {name: i for i, (name, _) in enumerate(STARTUP_COLUMNS, 1)}
    today = utc_today()
    for o in opps:
        is_new = o.key in new_keys
        ws.append([
            "NEW" if is_new else "", o.title, o.company, o.firm_type, o.focus, o.stage, o.hq, o.area, o.location,
            "Remote" if o.remote else "On-site/Hybrid", o.graduate_fit, o.graduate_evidence,
            o.years_required, o.sponsorship, o.employer_sponsor, o.uk_licence, o.uk_sponsored, o.us_h1b, o.posted,
            (today - o.posted).days if o.posted else None, o.platform, "Apply", "Tailor CV",
        ])
        row = ws.max_row
        for name, url in (("Apply", o.url), ("Tailor CV", o.tailor_link() if hasattr(o, "tailor_link") else "")):
            if url:
                link = ws.cell(row=row, column=col[name])
                link.hyperlink = url
                link.font = Font(color="0563C1", underline="single")
        ws.cell(row=row, column=col["Posted"]).number_format = "yyyy-mm-dd"
        if is_new:
            ws.cell(row=row, column=1).fill = NEW_FILL
        if o.graduate_fit in ("Graduate / junior role", "Welcomes graduates"):
            ws.cell(row=row, column=col["Graduate Fit"]).fill = YES_FILL
        if o.sponsorship == "Yes":
            ws.cell(row=row, column=col["Visa Sponsorship"]).fill = YES_FILL
        if (o.employer_sponsor or "").startswith("Yes"):
            ws.cell(row=row, column=col["Employer On Sponsor List"]).fill = YES_FILL
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions


SPONSOR_FINDER_COLUMNS = [
    ("Employer", 34), ("Jobs In This File", 10), ("New Jobs", 9), ("UK Sponsor Licence", 40),
    ("Registered Town", 16), ("UK CoS Latest Year", 12), ("UK People Sponsored (CoS)", 50),
    ("US H-1B Approvals", 42), ("More Jobs At This Sponsor", 16),
]


def _sponsor_finder_sheet(ws, jobs: list[Job], new_keys: set[str], startups: list) -> None:
    """One row per employer in this file with its sponsorship record, like the visa-sponsor-finder
    app (github.com/Maaz322131/visa-sponsor-finder) but limited to employers that are hiring for
    your roles. Biggest UK sponsors first."""
    from urllib.parse import quote_plus
    ws.title = "Sponsor Finder"
    ws.append([c for c, _ in SPONSOR_FINDER_COLUMNS])
    for i, (_, width) in enumerate(SPONSOR_FINDER_COLUMNS, 1):
        ws.column_dimensions[get_column_letter(i)].width = width
        cell = ws.cell(row=1, column=i)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(vertical="center", wrap_text=True)
    firms: dict[str, dict] = {}
    for j in list(jobs) + list(startups):
        if not j.company:
            continue
        f = firms.setdefault(j.company.strip().lower(), {"job": j, "count": 0, "new": 0})
        f["count"] += 1
        f["new"] += j.key in new_keys
    col = {name: i for i, (name, _) in enumerate(SPONSOR_FINDER_COLUMNS, 1)}

    def latest(j):
        n = getattr(j, "uk_latest", None)
        return 2 if n == -1 else (n or 0)  # "1-4" sorts just above zero

    for f in sorted(firms.values(), key=lambda f: (-latest(f["job"]), -f["count"], f["job"].company.lower())):
        j = f["job"]
        n = getattr(j, "uk_latest", None)
        town = getattr(j, "uk_town", "")
        ws.append([
            j.company, f["count"], f["new"] or None, getattr(j, "uk_licence", ""), town,
            "1-4" if n == -1 else n, getattr(j, "uk_sponsored", ""), getattr(j, "us_h1b", ""), "LinkedIn jobs",
        ])
        link = ws.cell(row=ws.max_row, column=col["More Jobs At This Sponsor"])
        link.hyperlink = ("https://www.linkedin.com/jobs/search/?keywords=" + quote_plus(j.company)
                          + "&location=" + quote_plus(town or "United Kingdom"))
        link.font = Font(color="0563C1", underline="single")
        if (getattr(j, "uk_licence", "") or "").startswith("Licensed"):
            ws.cell(row=ws.max_row, column=col["UK Sponsor Licence"]).fill = YES_FILL
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions


APPLICATION_COLUMNS = [("Stage", 12), ("Job Title", 45), ("Company", 28), ("Location", 26), ("Category", 22),
                       ("Source", 16), ("Applied On", 12), ("Updated", 12), ("Next Action", 18), ("Due", 12),
                       ("Note", 40), ("Link", 10)]


def _applications_sheet(ws, apps: list) -> None:
    """C7: your applications (data/applications.json), next actions due first."""
    ws.append([c for c, _ in APPLICATION_COLUMNS])
    for i, (_, width) in enumerate(APPLICATION_COLUMNS, 1):
        ws.column_dimensions[get_column_letter(i)].width = width
        ws.cell(row=1, column=i).font = Font(bold=True, color="FFFFFF")
        ws.cell(row=1, column=i).fill = HEADER_FILL
    if not apps:
        ws.append(["No applications logged yet. Use the 'Log an application' workflow on GitHub, or "
                   "python -m jobscraper.tracker add <link>."])
        return
    for a in sorted(apps, key=lambda a: (a.get("next_action_date") or "9999", a.get("updated", ""))):
        ws.append([a.get("stage"), a.get("title"), a.get("company"), a.get("location"), a.get("category"),
                   a.get("source"), a.get("applied_on"), a.get("updated"), a.get("next_action", ""),
                   a.get("next_action_date", ""), a.get("note", ""), "Open"])
        cell = ws.cell(row=ws.max_row, column=len(APPLICATION_COLUMNS))
        cell.hyperlink = a.get("url") or None
        cell.font = Font(color="0563C1", underline="single")
    ws.freeze_panes = "A2"


def _agencies(ws, store: dict) -> None:
    """C8: which recruitment agencies post your kind of role most often (last 30 days), so you can
    register with the 3 or 4 that matter."""
    from .filters import is_recruiter
    counts: dict[str, int] = {}
    for rec in store.values():
        if rec.get("excluded") in (None, "already shown in an earlier run") or rec.get("emailed"):
            if is_recruiter(rec.get("company", "")):
                counts[rec["company"]] = counts.get(rec["company"], 0) + 1
    if not counts:
        return
    ws.append([])
    ws.append(["Agencies posting your roles (last 30 days)", "Jobs"])
    for cell in ws[ws.max_row]:
        cell.font = Font(bold=True)
    for name, n in sorted(counts.items(), key=lambda x: -x[1])[:10]:
        ws.append([name, n])


def _summary_sheet(wb, jobs: list[Job], new_keys: set[str], stats: dict, hackathons: list | None = None,
                   startups: list | None = None, repeats: int | None = None) -> None:
    summary = wb.create_sheet("Run Summary")
    summary.column_dimensions["A"].width = 34
    summary.column_dimensions["B"].width = 18
    rows = [
        ("Run time (UTC)", datetime.now(timezone.utc).replace(tzinfo=None).strftime("%Y-%m-%d %H:%M")),
        ("New jobs in this file", len(jobs)),
        ("Duplicates of earlier runs (left out)", repeats if repeats is not None else ""),
        ("Offer visa sponsorship", sum(j.sponsorship == "Yes" for j in jobs)),
        ("At your target institutions", sum(bool(j.target_firm) for j in jobs)),
        ("Remote", sum(j.remote for j in jobs)),
        ("Graduate schemes", sum(j.graduate_scheme for j in jobs)),
        ("Internships", sum(j.internship for j in jobs)),
        ("UK government (NHS / Civil Service)", sum(bool(j.government) for j in jobs)),
        ("Posted by recruitment agencies", sum(j.recruiter for j in jobs)),
        ("Quant hackathons open to graduates", len(hackathons) if hackathons is not None else "not searched"),
        ("Startup & boutique roles for graduates", len(startups) if startups is not None else "not searched"),
        ("", ""),
        ("Source", "Jobs found this run"),
    ]
    rows += [(name, s["found"]) for name, s in stats.items()]
    rows += [("", ""), ("Source", "Failed requests")]
    rows += [(name, s["errors"]) for name, s in stats.items()]
    for r in rows:
        summary.append(list(r))
        if r[0] == "Source":
            for cell in summary[summary.max_row]:
                cell.font = Font(bold=True)
