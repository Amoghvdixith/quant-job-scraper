import pytest
import requests

from jobscraper.sources import careers


class _Resp:
    def __init__(self, status, payload=None, headers=None):
        self.status_code = status
        self._payload = payload or {"jobPostings": []}
        self.headers = headers or {}

    def json(self):
        return self._payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"{self.status_code} Client Error: Too Many Requests")


class _Session:
    def __init__(self, statuses, payload=None):
        self.statuses = list(statuses)
        self.payload = payload
        self.calls = 0
        self.bodies = []

    def post(self, api, json=None, timeout=None):
        self.calls += 1
        self.bodies.append(json)
        return _Resp(self.statuses.pop(0), self.payload)


class _Clock:
    def __init__(self):
        self.now = 1000.0
        self.slept = []

    def __call__(self):
        return self.now

    def sleep(self, t):
        self.slept.append(t)
        self.now += t


@pytest.fixture(autouse=True)
def _fresh():
    careers._workday_blocked.clear()
    careers._workday_last[0] = -1e9
    yield
    careers._workday_blocked.clear()
    careers._workday_last[0] = -1e9


def test_one_request_per_site_for_the_newest_postings():
    payload = {"jobPostings": [{"title": "Risk Analyst", "externalPath": "/job/London/Risk_R1",
                                "postedOn": "Posted Today", "locationsText": "London"}]}
    s = _Session([200], payload)
    site = {"id": "barclays.wd3/External", "institution": "Barclays", "platform": "workday"}
    jobs = careers._workday(s, site, {"max_age_days": 7})
    assert s.calls == 1
    assert s.bodies[0]["searchText"] == "" and s.bodies[0]["limit"] == careers.WORKDAY_LIMIT
    assert [j.title for j in jobs] == ["Risk Analyst"]


def test_workday_requests_are_kept_apart():
    clock = _Clock()
    for _ in range(3):
        careers._workday_post(_Session([200]), "https://a.wd1.myworkdayjobs.com/wday/cxs/a/b/jobs", {},
                              sleep=clock.sleep, clock=clock)
    # the first goes at once, each later one waits out the gap
    assert clock.slept == [careers.WORKDAY_GAP, careers.WORKDAY_GAP]


def test_a_429_is_waited_out_once():
    clock = _Clock()
    s = _Session([429, 200])
    r = careers._workday_post(s, "https://x.wd3.myworkdayjobs.com/wday/cxs/x/y/jobs", {},
                              sleep=clock.sleep, clock=clock)
    assert r.status_code == 200 and s.calls == 2
    assert careers.WORKDAY_429_WAIT in clock.slept
    assert not careers._workday_blocked.is_set()


def test_a_blocked_run_fails_the_other_workday_sites_fast():
    clock = _Clock()
    s = _Session([429] * careers.WORKDAY_429_TRIES)
    with pytest.raises(requests.HTTPError):
        careers._workday_post(s, "https://a.wd1.myworkdayjobs.com/wday/cxs/a/b/jobs", {},
                              sleep=clock.sleep, clock=clock)
    assert careers._workday_blocked.is_set()
    waited = len(clock.slept)
    s2 = _Session([429])
    with pytest.raises(requests.HTTPError):
        careers._workday_post(s2, "https://b.wd1.myworkdayjobs.com/wday/cxs/b/c/jobs", {},
                              sleep=clock.sleep, clock=clock)
    assert s2.calls == 0 and len(clock.slept) == waited    # no request and no wait once Workday is blocking


def test_descriptions_are_skipped_once_workday_is_blocking():
    from jobscraper.models import Job
    careers._workday_blocked.set()
    job = Job(source="Careers sites", title="Risk Analyst", company="Barclays", location="London",
              url="https://barclays.wd3.myworkdayjobs.com/External/job/London/Risk_R1", posted=None)
    assert careers.fetch_description(job) == ""


def _plan_firms(monkeypatch, blocked):
    from jobscraper import main
    sites = [{"institution": "Barclays", "platform": "workday", "id": "barclays.wd3/x"},
             {"institution": "Stripe", "platform": "greenhouse", "id": "stripe"}]
    insts = [{"name": n, "key": n.lower(), "sector": ""} for n in ("Barclays", "Stripe", "Jane Street", "Optiver")]
    monkeypatch.setattr(main.careers, "load_sites", lambda: sites)
    monkeypatch.setattr(main.institutions, "load", lambda: insts)
    cfg = {"sources": ["linkedin", "careers"], "linkedin_locations": [], "linkedin_remote_search": False,
           "linkedin_target_firms_per_run": 2, "linkedin_workday_firms_per_run": 1}
    return [name for name, _ in main.plan(cfg, [], 0, workday_blocked=blocked)["LinkedIn"]]


def test_workday_banks_are_searched_on_linkedin_while_workday_blocks(monkeypatch):
    names = _plan_firms(monkeypatch, blocked=True)
    assert names[0] == "firm Barclays (Workday blocked)"
    assert len([n for n in names if n.startswith("firm ")]) == 2      # still 2 firm slots in all
    assert "firm Stripe" not in names                                 # its own careers site still works


def test_workday_banks_stay_off_linkedin_when_workday_works(monkeypatch):
    names = _plan_firms(monkeypatch, blocked=False)
    assert not any("Barclays" in n for n in names)
    assert len(names) == 2


def test_workday_jobs_from_your_computer(tmp_path, monkeypatch):
    import json
    from datetime import datetime, timedelta, timezone
    from jobscraper import main
    from jobscraper.models import Job
    now = datetime(2026, 12, 13, 12, 0, tzinfo=timezone.utc)
    job = Job("Careers site (Workday)", "Market Risk Analyst", "Barclays", "London",
              "https://barclays.wd3.myworkdayjobs.com/External/job/London/Risk_R1")
    path = tmp_path / "workday_jobs.json"
    path.write_text(json.dumps({"fetched_utc": (now - timedelta(hours=2)).isoformat(),
                                "jobs": [{**job.to_dict(), "description": "Full ad text"}]}))
    jobs = main.workday_from_file(now, path)
    assert [j.title for j in jobs] == ["Market Risk Analyst"] and jobs[0].description == "Full ad text"
    # Too old: GitHub asks Workday itself (or uses the LinkedIn stand-ins) instead.
    assert main.workday_from_file(now + timedelta(hours=7), path) is None
    assert main.workday_from_file(now, tmp_path / "missing.json") is None

    # With the file, Workday sites aren't asked from GitHub and need no LinkedIn stand-ins.
    sites = [{"institution": "Barclays", "platform": "workday", "id": "barclays.wd3/x"},
             {"institution": "Stripe", "platform": "greenhouse", "id": "stripe"}]
    insts = [{"name": n, "key": n.lower(), "sector": ""} for n in ("Barclays", "Stripe", "Jane Street")]
    monkeypatch.setattr(main.careers, "load_sites", lambda: sites)
    monkeypatch.setattr(main.institutions, "load", lambda: insts)
    cfg = {"sources": ["linkedin", "careers"], "linkedin_locations": [], "linkedin_remote_search": False,
           "linkedin_target_firms_per_run": 2, "linkedin_workday_firms_per_run": 1}
    tasks = main.plan(cfg, [], 0, workday_blocked=True, workday_local=jobs)
    names = [n for n, _ in tasks["Careers sites"]]
    assert names == ["Stripe", main.WORKDAY_LOCAL_TASK]
    assert tasks["Careers sites"][1][1]({})[0].title == "Market Risk Analyst"
    assert not any("Workday blocked" in n for n, _ in tasks["LinkedIn"])


def test_workday_reads_more_pages_when_asked():
    from jobscraper.sources import careers
    careers._workday_blocked.clear()
    careers._workday_last[0] = -1e9
    today = [{"title": f"Analyst {i}", "postedOn": "Posted Today", "externalPath": f"/job/{i}"} for i in range(20)]
    old = [{"title": "Old", "postedOn": "Posted 30+ Days Ago", "externalPath": "/job/old"}] * 20

    class S:
        def __init__(self):
            self.pages = [today, old, today]
            self.calls = 0

        def post(self, url, json=None, timeout=None):
            self.calls += 1
            body = {"jobPostings": self.pages[json["offset"] // 20]}
            return type("R", (), {"status_code": 200, "json": lambda self: body, "raise_for_status": lambda self: None})()

    s = S()
    old_gap = careers.WORKDAY_GAP
    careers.WORKDAY_GAP = 0
    try:
        site = {"id": "barclays.wd3/External", "institution": "Barclays", "platform": "workday"}
        assert len(careers._workday(s, site, {"max_age_days": 5})) == 20 and s.calls == 1
        s2 = S()
        assert len(careers._workday(s2, site, {"max_age_days": 5, "workday_pages": 3})) == 20
        assert s2.calls == 2   # stopped at the page where every posting was too old
    finally:
        careers.WORKDAY_GAP = old_gap


def test_keep_awake_asks_windows_and_releases(monkeypatch):
    import ctypes
    import types
    from jobscraper import workday_local
    calls = []
    fake = types.SimpleNamespace(kernel32=types.SimpleNamespace(
        SetThreadExecutionState=lambda flags: calls.append(flags) or 1))
    monkeypatch.setattr(workday_local.sys, "platform", "win32")
    monkeypatch.setattr(ctypes, "windll", fake, raising=False)
    assert workday_local.keep_awake(True) is True
    assert workday_local.keep_awake(False) is True
    assert calls == [0x80000001, 0x80000000]


def test_keep_awake_does_nothing_off_windows(monkeypatch):
    from jobscraper import workday_local
    monkeypatch.setattr(workday_local.sys, "platform", "linux")
    assert workday_local.keep_awake(True) is False
