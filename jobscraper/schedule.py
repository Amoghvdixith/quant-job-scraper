"""When runs should start, from email_times in config.yaml.

  python -m jobscraper.schedule due    prints "true" if no email has gone out for the latest slot
  python -m jobscraper.schedule wait   prints the seconds until the next run should start
                                       (at most MAX_WAIT_SECONDS)
  python -m jobscraper.schedule wait-local
                                       prints the seconds until your PC's Workday and LinkedIn job
                                       should start: LOCAL_LEAD_MINUTES before the next run (0 if
                                       that time has passed)
  python -m jobscraper.schedule kick   starts the digest workflow if an email is due and no
                                       digest run is queued or running (needs GITHUB_TOKEN
                                       and GITHUB_REPOSITORY; used by the Workday job on your PC)
"""
from __future__ import annotations

import json
import os
import sys
import urllib.request
from datetime import datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import yaml

ROOT = Path(__file__).resolve().parent.parent
LAST_EMAIL = ROOT / "data" / "last_email_utc"
# A GitHub job is stopped after 6 hours, and the timer job allows itself 355 minutes. Slots can
# be up to 12 hours apart, so the timer never waits longer than this: when it wakes early, the
# run it starts finds no email due, skips the scrape, and its own timer waits the rest.
MAX_WAIT_SECONDS = 5 * 3600 + 30 * 60
# Your PC's job (workday-local.yml) takes about 45 minutes; it is started this long before each
# digest run, so its files are fresh for every email. Before, it ran on its own 3-hourly schedule,
# which GitHub often delays or skips, so the 18:00 email regularly had a Workday file too old to use.
LOCAL_LEAD_MINUTES = 60


def run_starts(cfg: dict, around: datetime) -> list[datetime]:
    """Run start times (UTC) from yesterday to tomorrow."""
    tz = ZoneInfo(cfg.get("email_timezone", "UTC"))
    lead = timedelta(minutes=cfg.get("run_lead_minutes", 40))
    local_day = around.astimezone(tz).date()
    starts = []
    for offset in (-1, 0, 1):
        day = local_day + timedelta(days=offset)
        for hhmm in cfg["email_times"]:
            h, m = map(int, hhmm.split(":"))
            starts.append(datetime.combine(day, time(h, m), tz).astimezone(timezone.utc) - lead)
    return sorted(starts)


def latest_start(cfg: dict, now: datetime) -> datetime:
    return max(s for s in run_starts(cfg, now) if s <= now)


def next_start(cfg: dict, now: datetime) -> datetime:
    return min(s for s in run_starts(cfg, now) if s > now)


def slot_number(cfg: dict, now: datetime) -> int:
    """A different number for every email slot (day * slots per day + slot index), so each of
    the day's runs searches a different part of the rotation."""
    tz = ZoneInfo(cfg.get("email_timezone", "UTC"))
    lead = timedelta(minutes=cfg.get("run_lead_minutes", 40))
    email = (latest_start(cfg, now) + lead).astimezone(tz)
    times = sorted(cfg["email_times"])
    return email.date().toordinal() * len(times) + times.index(email.strftime("%H:%M"))


def wait_seconds(cfg: dict, now: datetime) -> int:
    return min(int((next_start(cfg, now) - now).total_seconds()) + 5, MAX_WAIT_SECONDS)


def wait_local_seconds(cfg: dict, now: datetime, lead_minutes: int = LOCAL_LEAD_MINUTES) -> int:
    """Seconds until the PC job should start for the next digest run (0 when that is now or past)."""
    start = next_start(cfg, now) - timedelta(minutes=lead_minutes)
    return max(0, min(int((start - now).total_seconds()), MAX_WAIT_SECONDS))


def is_due(cfg: dict, now: datetime, last_email: datetime | None) -> bool:
    return last_email is None or last_email < latest_start(cfg, now)


def _last_email() -> datetime | None:
    try:
        return datetime.fromisoformat(LAST_EMAIL.read_text().strip().replace("Z", "+00:00"))
    except (OSError, ValueError):
        return None


def _github(method: str, path: str, body: dict | None = None) -> dict:
    req = urllib.request.Request(
        f"https://api.github.com/repos/{os.environ['GITHUB_REPOSITORY']}/{path}",
        data=json.dumps(body).encode() if body is not None else None, method=method,
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
                 "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        raw = r.read()
    return json.loads(raw) if raw else {}


def digest_active(api=_github) -> bool:
    """True when a digest run is queued or running (its own timer will start the next one)."""
    for status in ("in_progress", "queued"):
        runs = api("GET", f"actions/workflows/scrape.yml/runs?status={status}&per_page=5")
        if runs.get("total_count", 0):
            return True
    return False


def kick(cfg: dict, now: datetime, last_email: datetime | None, api=_github) -> str:
    """Restarts the digest chain when it has broken (a timer died and GitHub's hourly
    schedule hasn't caught it, as on 21 Dec 2026 when the 12:00 email never went out)."""
    if not is_due(cfg, now, last_email):
        return "no email due"
    if digest_active(api):
        return "a digest run is already on its way"
    api("POST", "actions/workflows/scrape.yml/dispatches",
        {"ref": "main", "inputs": {"send_email": "true", "chained": "true"}})
    return "email overdue, started the digest"


def main() -> None:
    cfg = yaml.safe_load((ROOT / "config.yaml").read_text())
    now = datetime.now(timezone.utc)
    if sys.argv[1:] == ["due"]:
        print("true" if is_due(cfg, now, _last_email()) else "false")
    elif sys.argv[1:] == ["wait"]:
        print(wait_seconds(cfg, now))
    elif sys.argv[1:] == ["wait-local"]:
        print(wait_local_seconds(cfg, now))
    elif sys.argv[1:] == ["kick"]:
        print(kick(cfg, now, _last_email()))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
