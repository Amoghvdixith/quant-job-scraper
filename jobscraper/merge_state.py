"""D3: saves a digest run's state to git without throwing away what another run saved meanwhile.

The digest used to commit its data files and, on a push conflict, run `git pull --rebase -X theirs`,
which kept this run's copy of each file and dropped the other copy. The Workday job on your PC pushes
to the same branch, and a lost seen-listings entry means a job is emailed twice. Now the workflow:

    python -m jobscraper.merge_state save /tmp/state      # after the run: keep this run's files aside
    git fetch origin main && git reset --hard FETCH_HEAD  # start from what is on GitHub now
    python -m jobscraper.merge_state restore /tmp/state   # put this run's files back, merged
    git add ... && git commit && git push                 # a plain fast-forward push

"restore" merges the files where both sides matter: seen listings and applications are combined
(union), and in jobs.json a job marked emailed on either side stays emailed. For the other files this
run's copy is used. Files this run doesn't write (the PC's Workday and LinkedIn files) are left as
they are on GitHub.
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

from . import dedup
from .util import load_json, save_json

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
# Files this run's copy simply replaces.
OURS = ["last_run.json", "sponsor_registers.json", "sponsor_details.json", "uk_cos.json", "hackathons.json",
        "startups.json", "last_email_utc", "descriptions.json", "health.json", "HEALTH.md"]
MERGED = ["seen_listings.json", "jobs.json", "applications.json"]


def save(tmp: Path, data: Path = DATA) -> None:
    tmp.mkdir(parents=True, exist_ok=True)
    for name in OURS + MERGED:
        if (data / name).exists():
            shutil.copy2(data / name, tmp / name)


def merge_seen(ours: Path, theirs: Path, out: Path) -> int:
    """Every listing either side has shown. Returns how many came only from the other side."""
    store = dedup.SeenStore(ours)
    added = 0
    if theirs.exists():
        other = json.loads(theirs.read_text(encoding="utf-8"))
        for rec in other.get("listings", []):
            listing = dedup.Listing(**{k: v for k, v in rec.items() if k in dedup.Listing.__dataclass_fields__})
            added += store.add(listing, listing.kind, listing.last_seen or listing.first_shown)
    store.path = out
    store.save()
    return added


def merge_jobs(ours: dict, theirs: dict) -> dict:
    """This run's job store, plus jobs only the other side has; emailed on either side stays emailed."""
    out = dict(ours)
    for key, rec in theirs.items():
        if key not in out:
            out[key] = rec
        elif rec.get("emailed") and not out[key].get("emailed"):
            out[key] = {**out[key], "emailed": True}
    return out


def merge_applications(ours: list, theirs: list) -> list:
    """Applications from both sides; for the same one (link or posting id), the latest update wins."""
    def ident(a):
        return a.get("req_id") or a.get("url")
    best: dict = {}
    for a in list(theirs) + list(ours):
        k = ident(a)
        if k not in best or a.get("updated", "") >= best[k].get("updated", ""):
            best[k] = a
    return list(best.values())


def restore(tmp: Path, data: Path = DATA) -> None:
    for name in OURS:
        if (tmp / name).exists():
            shutil.copy2(tmp / name, data / name)
    if (tmp / "seen_listings.json").exists():
        merge_seen(tmp / "seen_listings.json", data / "seen_listings.json", data / "seen_listings.json")
    if (tmp / "jobs.json").exists():
        save_json(data / "jobs.json", merge_jobs(load_json(tmp / "jobs.json", {}), load_json(data / "jobs.json", {}) or {}))
    if (tmp / "applications.json").exists():
        ours = (load_json(tmp / "applications.json", {}) or {}).get("applications", [])
        theirs = (load_json(data / "applications.json", {}) or {}).get("applications", [])
        from .tracker import save as save_apps
        save_apps(merge_applications(ours, theirs), data / "applications.json")


def main() -> None:
    if len(sys.argv) != 3 or sys.argv[1] not in ("save", "restore"):
        sys.exit(__doc__)
    (save if sys.argv[1] == "save" else restore)(Path(sys.argv[2]))


if __name__ == "__main__":
    main()
