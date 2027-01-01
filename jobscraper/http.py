from __future__ import annotations

import logging
import random
import threading
import time
from urllib.parse import urlsplit

import requests

log = logging.getLogger(__name__)

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Safari/537.36",
]


def session() -> requests.Session:
    s = requests.Session()
    s.headers.update({
        "User-Agent": random.choice(USER_AGENTS),
        "Accept-Language": "en-GB,en;q=0.9",
    })
    return s


# LinkedIn started refusing most of GitHub's requests in late December 2026 (429 Too Many Requests:
# 4,766 jobs a run fell to 778). Each thread used to wait 10-30 s and try again on its own, so
# several threads kept hitting a site that had just said "slow down". Now a 429 puts the whole host
# on a shared cool-down that every thread respects, growing with each 429 in a row (and following
# the site's Retry-After when it sends one), and a success resets it.
COOLDOWN_STEPS = (30, 60, 120, 240, 300)
_cooldown_lock = threading.Lock()
_cooldown: dict[str, dict] = {}   # host -> {"until": monotonic time, "streak": 429s in a row, "total": 429s this run}


def _host(url: str) -> str:
    return urlsplit(url).netloc.lower()


def _wait_for_host(host: str, sleep=time.sleep, clock=time.monotonic) -> None:
    with _cooldown_lock:
        until = _cooldown.get(host, {}).get("until", 0.0)
    gap = until - clock()
    if gap > 0:
        sleep(gap)


def note_rate_limited(host: str, retry_after: str | None = None, clock=time.monotonic) -> float:
    """Starts (or lengthens) the host's cool-down after a 429. Returns its length in seconds."""
    with _cooldown_lock:
        rec = _cooldown.setdefault(host, {"until": 0.0, "streak": 0, "total": 0})
        rec["streak"] += 1
        rec["total"] += 1
        wait = COOLDOWN_STEPS[min(rec["streak"], len(COOLDOWN_STEPS)) - 1]
        try:
            wait = max(wait, min(int(retry_after or ""), 600))
        except ValueError:
            pass
        rec["until"] = max(rec["until"], clock() + wait)
        return wait


def note_ok(host: str) -> None:
    with _cooldown_lock:
        if host in _cooldown:
            _cooldown[host]["streak"] = 0


def rate_limit_total(host_part: str) -> int:
    """How many 429s hosts containing host_part sent this run (for the health report)."""
    with _cooldown_lock:
        return sum(v["total"] for h, v in _cooldown.items() if host_part in h)


def polite_get(s: requests.Session, url: str, *, delay=(1.5, 3.5), retries=3, sleep=time.sleep,
               **kwargs) -> requests.Response | None:
    """GET with a random pause before each request, a shared per-host cool-down after 429s,
    and backoff on 5xx."""
    host = _host(url)
    for attempt in range(retries):
        _wait_for_host(host, sleep)
        sleep(random.uniform(*delay))
        try:
            r = s.get(url, timeout=30, **kwargs)
        except requests.RequestException as e:
            log.warning("GET %s failed: %s", url, e)
            continue
        s.last_status = r.status_code
        if r.status_code == 200:
            note_ok(host)
            return r
        if r.status_code in (429, 999):
            wait = note_rate_limited(host, r.headers.get("Retry-After"))
            log.warning("GET %s -> %s, %s cooling down for %ss", url, r.status_code, host, wait)
            continue
        if r.status_code in (500, 502, 503):
            wait = 10 * (attempt + 1)
            log.warning("GET %s -> %s, waiting %ss", url, r.status_code, wait)
            sleep(wait)
            continue
        log.warning("GET %s -> %s", url, r.status_code)
        return None
    return None
