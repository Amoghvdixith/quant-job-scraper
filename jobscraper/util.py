"""Small helpers shared by every module: atomic saves (D2) and one clock (D6)."""
from __future__ import annotations

import json
import os
from datetime import date, datetime, timezone
from pathlib import Path


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def utc_today() -> date:
    """Today's date in UTC. Job ages are judged on this everywhere, so a run on GitHub (UTC) and a
    run on your PC (UK time, or another zone) agree near midnight (D6)."""
    return utc_now().date()


def save_text(path: Path, text: str) -> None:
    """Writes a file so that it is either the old version or the new one, never half-written (D2).
    The text goes to a temporary file next to it first, then replaces the old file in one step."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)  # atomic on the same disk, on Windows too


def save_json(path: Path, data, **dump_args) -> None:
    dump_args.setdefault("indent", 1)
    dump_args.setdefault("sort_keys", True)
    save_text(path, json.dumps(data, **dump_args))


def load_json(path: Path, default=None):
    """Reads a JSON file. A missing file gives `default`; a broken file raises, so damage is noticed
    instead of being read as empty."""
    try:
        text = Path(path).read_text(encoding="utf-8")
    except FileNotFoundError:
        return default
    return json.loads(text)
