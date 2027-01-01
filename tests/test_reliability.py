"""Tests for the 1 Jan 2027 reliability, coverage and job-search fixes."""
import json
from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
import yaml

from jobscraper import filters, http, scoring, tracker, util
from jobscraper.models import Job

CFG = yaml.safe_load(open("config.yaml"))


def test_save_is_atomic_and_leaves_no_temp_file(tmp_path, monkeypatch):
    """D2: a crash while writing leaves the old file, not half a file."""
    path = tmp_path / "jobs.json"
    util.save_json(path, {"a": 1})

    def crash(*a, **k):
        raise OSError("disk full")
    monkeypatch.setattr(util.os, "replace", crash)
    with pytest.raises(OSError):
        util.save_json(path, {"a": 2})
    assert json.loads(path.read_text()) == {"a": 1}


def test_broken_json_is_noticed(tmp_path):
    path = tmp_path / "x.json"
    path.write_text("{half")
    with pytest.raises(ValueError):
        util.load_json(path, {})
    assert util.load_json(tmp_path / "missing.json", {}) == {}


def test_rate_limit_cooldown_is_shared_and_grows(monkeypatch):
    """LinkedIn block: a 429 cools the whole host down, longer each time, Retry-After respected."""
    http._cooldown.clear()
    clock = [1000.0]
    assert http.note_rate_limited("www.linkedin.com", clock=lambda: clock[0]) == 30
    assert http.note_rate_limited("www.linkedin.com", clock=lambda: clock[0]) == 60
    assert http.note_rate_limited("www.linkedin.com", "400", clock=lambda: clock[0]) == 400
    http.note_ok("www.linkedin.com")
    assert http.note_rate_limited("www.linkedin.com", clock=lambda: clock[0]) == 30
    assert http.rate_limit_total("linkedin") == 4
    http._cooldown.clear()


def test_polite_get_waits_out_the_cooldown(monkeypatch):
    http._cooldown.clear()
    slept = []
    responses = iter([SimpleNamespace(status_code=429, headers={}), SimpleNamespace(status_code=200, headers={})])

    class S:
        def get(self, url, timeout, **kw):
            return next(responses)
    r = http.polite_get(S(), "https://www.linkedin.com/x", delay=(0, 0), sleep=slept.append)
    assert r.status_code == 200
    assert max(slept) >= 29  # waited for the cool-down before trying again
    http._cooldown.clear()


def test_config_typos_stop_the_run():
    """D11"""
    from jobscraper.config_check import problems
    assert problems(CFG) == []
    bad = {**CFG, "max_age_dayz": 5, "max_age_days": "5"}
    found = problems(bad)
    assert any("max_age_dayz" in p and "max_age_days" in p for p in found)
    assert any("'max_age_days' should be int" in p for p in found)


def test_stale_workday_file_is_still_used(tmp_path):
    """Workday dropouts: a file 8-36 hours old is used, with the LinkedIn stand-ins."""
    from jobscraper import main
    now = datetime(2027, 1, 1, 17, 0, tzinfo=timezone.utc)
    job = Job("Careers site (Workday)", "Market Risk Analyst", "Barclays", "London", "https://b.wd3.myworkdayjobs.com/x/job/1")
    path = tmp_path / "w.json"
    path.write_text(json.dumps({"fetched_utc": (now - timedelta(hours=12)).isoformat(), "jobs": [job.to_dict()]}))
    assert main.workday_from_file(now, path) is None
    assert len(main.workday_from_file(now, path, max_age_hours=main.WORKDAY_FILE_STALE_HOURS)) == 1
    assert round(main.file_age_hours(path, now)) == 12


def test_plan_uses_the_pcs_linkedin_searches_and_looks_back_further_in_rotation(monkeypatch):
    from jobscraper import main
    monkeypatch.setattr(main.careers, "load_sites", lambda: [])
    monkeypatch.setattr(main.institutions, "load", lambda: [])
    roles = [{"id": "T1-1", "title": "Market Risk Analyst", "keywords": ["Market Risk Analyst"], "tier": 1}]
    cfg = {"sources": ["linkedin"], "linkedin_locations": ["Worldwide", "United Kingdom"],
           "linkedin_rotating_locations": ["Spain"], "linkedin_locations_per_run": 1,
           "linkedin_remote_search": False, "linkedin_target_firms_per_run": 0}
    local = [Job("LinkedIn", "Market Risk Analyst", "Barclays", "London", "https://www.linkedin.com/jobs/view/1")]
    names = [n for n, _ in main.plan(cfg, roles, 0, linkedin_local=local)["LinkedIn"]]
    assert names == [main.LINKEDIN_LOCAL_TASK, "Market Risk Analyst @ Spain"]
    names = [n for n, _ in main.plan(cfg, roles, 0)["LinkedIn"]]
    assert names[:2] == ["Market Risk Analyst @ Worldwide", "Market Risk Analyst @ United Kingdom"]


def test_pc_job_starts_an_hour_before_the_digest():
    from jobscraper import schedule
    cfg = {"email_times": ["18:00"], "email_timezone": "Europe/London", "run_lead_minutes": 75}
    now = datetime(2027, 1, 1, 12, 0, tzinfo=timezone.utc)   # digest starts 16:45 UTC
    assert schedule.wait_local_seconds(cfg, now) == int(timedelta(hours=3, minutes=45).total_seconds())
    assert schedule.wait_local_seconds(cfg, datetime(2027, 1, 1, 16, 30, tzinfo=timezone.utc)) == 0


def test_closed_careers_jobs_are_marked(monkeypatch):
    """A11"""
    from jobscraper import main
    monkeypatch.setattr(main.careers, "load_sites", lambda: [{"institution": "Stripe", "platform": "greenhouse", "id": "s"},
                                                             {"institution": "Barclays", "platform": "workday", "id": "b"}])
    store = {
        "a": {"company": "Stripe", "source": "Careers site (Greenhouse)", "url": "https://gh/1"},
        "b": {"company": "Stripe", "source": "Careers site (Greenhouse)", "url": "https://gh/2"},
        "c": {"company": "Barclays", "source": "Careers site (Workday)", "url": "https://wd/1"},
    }
    raw = [Job("Careers site (Greenhouse)", "Quant", "Stripe", "London", "https://gh/1")]
    assert main.mark_closed_jobs(store, raw, ["Stripe", "Barclays"]) == 1
    assert store["b"]["sponsorship_evidence"] == "posting closed"
    assert "sponsorship_evidence" not in store["c"]   # Workday shows only the newest pages


def test_undated_jobs_are_counted_not_silently_dropped():
    """A10"""
    from jobscraper import main
    matcher = filters.RoleMatcher(yaml.safe_load(open("roles.yaml"))["roles"])
    jobs = [Job("Careers site (Greenhouse)", "Market Risk Analyst", "Stripe", "London", "https://gh/1"),
            Job("Careers site (Workday)", "Market Risk Analyst", "Barclays", "London", "https://wd/1")]
    counts = {}
    kept = main.apply_filters(jobs, CFG, matcher, counts)
    assert len(kept) == 1
    assert counts == {"undated (Workday)": 1, "undated, kept and aged from first seen": 1}


def test_score_puts_strong_jobs_first():
    """C6, C9"""
    good = Job("Careers site (Workday)", "Market Risk Analyst", "Barclays", "London, UK", "https://x/1",
               apply_url="https://x/1", posted=date.today(), tier=1, role_id="T1-1", sponsorship="Yes",
               employer_sponsor="Yes (UK register)", uk_latest=500, salary_min=40000,
               description="VaR, expected shortfall, Python and SQL for market risk reporting.")
    weak = Job("LinkedIn", "Risk Analyst", "Tiny Ltd", "London, UK", "https://www.linkedin.com/jobs/view/2",
               posted=date.today() - timedelta(days=4), tier=2, easy_apply=True, salary_min=25000,
               visa_route="Graduate visa only (no sponsorship offered)")
    assert scoring.score(good, CFG) > 85
    assert scoring.score(weak, CFG, "Risk Analyst") < 35
    assert "role fit" in good.score_parts


def test_tracker_logs_moves_and_spots_repeats(tmp_path):
    """C7"""
    path = tmp_path / "applications.json"
    url = "https://barclays.wd3.myworkdayjobs.com/External/job/London/Market-Risk-Analyst_R0123456"
    jobs = {"k": {"url": url, "title": "Market Risk Analyst", "company": "Barclays", "category": "Market Risk",
                  "sources": ["Careers site (Workday)"]}}
    app = tracker.add(url, today=date(2027, 1, 4), path=path, jobs=jobs)
    assert app["req_id"] == "R0123456" and app["title"] == "Market Risk Analyst"
    assert app["next_action"] == "Follow up" and app["next_action_date"] == "2027-01-14"
    tracker.add(url, stage="Interview", today=date(2027, 1, 10), path=path, jobs=jobs)
    apps = tracker.load(path)
    assert len(apps) == 1 and apps[0]["stage"] == "Interview"
    repost = Job("LinkedIn", "Market Risk Analyst", "Barclays", "London", "https://www.linkedin.com/jobs/view/99")
    assert tracker.applied_stage(repost, apps) == "Interview"
    s = tracker.summary(apps)
    assert s["by_category"]["Market Risk"] == {"applied": 1, "interviews": 1}
    assert "Weekly application summary" in tracker.summary_html(apps, date(2027, 1, 11))   # a Monday


def test_merge_state_keeps_both_sides(tmp_path):
    """D3: nothing another run saved is thrown away."""
    from jobscraper import merge_state
    assert merge_state.merge_jobs({"a": {"emailed": False}}, {"a": {"emailed": True}, "b": {"x": 1}}) == \
        {"a": {"emailed": True}, "b": {"x": 1}}
    apps = merge_state.merge_applications([{"url": "u", "updated": "2027-01-02", "stage": "Interview"}],
                                          [{"url": "u", "updated": "2027-01-01", "stage": "Applied"},
                                           {"url": "v", "updated": "2027-01-01"}])
    assert sorted(a["url"] for a in apps) == ["u", "v"] and next(a for a in apps if a["url"] == "u")["stage"] == "Interview"
    row = {"title": "Quant", "company": "Acme", "location": "London", "url": "https://x/{}", "kind": "job",
           "first_shown": "2027-01-01T00:00:00", "last_seen": "2027-01-01T00:00:00"}

    def seen(path, n):
        path.write_text(json.dumps({"listings": [{**row, "url": row["url"].format(n), "urls": [row["url"].format(n)],
                                                  "title": f"Quant {n}"}]}))
    ours, theirs = tmp_path / "ours.json", tmp_path / "theirs.json"
    seen(ours, 1)
    seen(theirs, 2)
    assert merge_state.merge_seen(ours, theirs, theirs) == 1
    assert len(json.loads(theirs.read_text())["listings"]) == 2


def test_oracle_and_smartrecruiters_ads_are_read():
    """A3: these ads used to stay unread."""
    from jobscraper.sources import careers

    class R:
        def __init__(self, data):
            self.data = data

        def raise_for_status(self):
            pass

        def json(self):
            return self.data
    job = Job("Careers site (Smartrecruiters)", "Risk Analyst", "Visa", "London", "https://jobs.smartrecruiters.com/Visa/744000012345678")
    got = []
    text = careers._smartrecruiters_description(job, get=lambda url: got.append(url) or R(
        {"jobAd": {"sections": {"jobDescription": {"text": "<p>Model risk work.</p>"}, "qualifications": {"text": "Python"}}}}))
    assert text == "Model risk work. Python" and got[0].endswith("/companies/Visa/postings/744000012345678")
    job = Job("Careers site (Oracle)", "CIB Risk Analyst", "JPMorgan Chase", "London",
              "https://jpmc.fa.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX_1001/job/210555")
    text = careers._oracle_description(job, get=lambda url, params: R(
        {"items": [{"ExternalDescriptionStr": "<b>Market risk</b> analyst", "ExternalQualificationsStr": "Degree"}]}))
    assert text == "Market risk analyst Degree"


def test_reed_results_become_jobs():
    """B3"""
    from jobscraper.sources import reed
    job = reed.to_job({"jobId": 5123456, "jobTitle": "Graduate Risk Analyst", "employerName": "Lloyds",
                       "locationName": "Leeds", "date": "30/12/2026", "minimumSalary": 32000,
                       "jobUrl": "https://www.reed.co.uk/jobs/graduate-risk-analyst/5123456"}, "x")
    assert job.posted == date(2026, 12, 30) and job.location == "Leeds, United Kingdom"
    assert filters.salary_gbp(job.description) == 32000


def test_linkedin_searches_from_the_pc(tmp_path, monkeypatch):
    from jobscraper import workday_local
    monkeypatch.setattr(workday_local, "LINKEDIN_FILE", tmp_path / "li.json")
    roles = [{"id": "T1-1", "title": "Market Risk Analyst", "keywords": ["Market Risk Analyst"], "tier": 1,
              "category": "Market Risk"}]
    hits = [Job("LinkedIn", "Market Risk Analyst", "Barclays", "London, UK", "https://www.linkedin.com/jobs/view/1"),
            Job("LinkedIn", "Senior Market Risk Analyst", "Barclays", "London, UK", "https://www.linkedin.com/jobs/view/2")]
    out = workday_local.run_linkedin({**CFG, "linkedin_locations": ["United Kingdom"]}, roles,
                                     search=lambda role, cfg, stats, loc: hits, read=lambda job: "Full ad")
    assert [j["title"] for j in out["jobs"]] == ["Market Risk Analyst"] and out["jobs"][0]["description"] == "Full ad"
    assert json.loads((tmp_path / "li.json").read_text())["searches"] == 1


def test_health_report_treats_the_workday_block_as_known(tmp_path):
    """D4"""
    from jobscraper.healer import Healer
    h = Healer.load(tmp_path / "health.json", sleep=lambda s: None)
    h.workday_file_hours = 3.0
    for i in range(10):
        h.call_site(f"Bank {i}", lambda st: (_ for _ in ()).throw(
            Exception("429 Too Many Requests: Workday is refusing this run (x not tried)")), {})
    h.check_sources({})
    assert not [e for e in h.events if e.kind == "problem"]
    assert any(e.area == "Workday" and "3 hours old" in e.action for e in h.events)
