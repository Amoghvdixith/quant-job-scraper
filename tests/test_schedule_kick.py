from datetime import datetime, timezone

from jobscraper import schedule

CFG = {"email_times": ["00:00", "06:00", "12:00", "18:00"], "email_timezone": "Europe/London",
       "run_lead_minutes": 75}
NOW = datetime(2026, 12, 21, 14, 54, tzinfo=timezone.utc)   # 12:00 slot started 10:45


def fake_api(active=0):
    calls = []

    def api(method, path, body=None):
        calls.append((method, path, body))
        return {"total_count": active} if method == "GET" else {}
    return api, calls


def test_kick_starts_digest_when_email_overdue_and_nothing_running():
    api, calls = fake_api(active=0)
    last = datetime(2026, 12, 21, 5, 39, tzinfo=timezone.utc)
    assert "started" in schedule.kick(CFG, NOW, last, api)
    method, path, body = calls[-1]
    assert (method, path) == ("POST", "actions/workflows/scrape.yml/dispatches")
    assert body["inputs"]["chained"] == "true"


def test_kick_leaves_a_running_digest_alone():
    api, calls = fake_api(active=1)
    last = datetime(2026, 12, 21, 5, 39, tzinfo=timezone.utc)
    schedule.kick(CFG, NOW, last, api)
    assert all(m == "GET" for m, _, _ in calls)


def test_kick_does_nothing_when_email_already_sent():
    api, calls = fake_api(active=0)
    last = datetime(2026, 12, 21, 11, 40, tzinfo=timezone.utc)
    assert schedule.kick(CFG, NOW, last, api) == "no email due"
    assert calls == []
