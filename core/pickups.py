"""Pickups: in-flight project state, one file per active project.

Format:

    ---
    name: project-slug
    last_updated: YYYY-MM-DD
    ---

    Status: Active | Shelved | Complete

    ## What shipped
    ...

    ## Open threads
    ...

    ## Next steps
    ...

Pickups are cold-read surfaces: full prose for a reader with no session
context, external IDs always paired with human-readable labels. Open
threads are write-time hypotheses — re-verify upstream before acting.
On completion, the file moves to _archive/.
"""

from __future__ import annotations

import datetime as _dt
import os
import re
import shutil
from dataclasses import dataclass

from .memory import parse_frontmatter

STATUS_RE = re.compile(r"^Status:\s*(\w+)", re.MULTILINE)
DEFAULT_STALE_DAYS = 14


@dataclass
class Pickup:
    path: str
    name: str = ""
    last_updated: str = ""
    status: str = ""
    body: str = ""

    @property
    def filename(self) -> str:
        return os.path.basename(self.path)

    def age_days(self, today: _dt.date | None = None) -> int | None:
        if not self.last_updated:
            return None
        try:
            stamp = _dt.date.fromisoformat(str(self.last_updated))
        except ValueError:
            return None
        return ((today or _dt.date.today()) - stamp).days


def load_pickup(path: str) -> Pickup:
    with open(path, encoding="utf-8") as fh:
        meta, body = parse_frontmatter(fh.read())
    match = STATUS_RE.search(body)
    return Pickup(
        path=path,
        name=str(meta.get("name", "") or ""),
        last_updated=str(meta.get("last_updated", "") or ""),
        status=match.group(1) if match else "",
        body=body,
    )


def load_pickups(pickups_dir: str) -> list[Pickup]:
    out: list[Pickup] = []
    if not os.path.isdir(pickups_dir):
        return out
    for entry in sorted(os.listdir(pickups_dir)):
        full = os.path.join(pickups_dir, entry)
        if entry.endswith(".md") and os.path.isfile(full):
            try:
                out.append(load_pickup(full))
            except (OSError, UnicodeDecodeError):
                continue
    return out


def active_pickups(pickups_dir: str) -> list[Pickup]:
    return [p for p in load_pickups(pickups_dir) if p.status.lower() != "complete"]


def stale_pickups(
    pickups_dir: str,
    today: _dt.date | None = None,
    max_age_days: int = DEFAULT_STALE_DAYS,
) -> list[tuple[Pickup, int | None]]:
    """Active pickups whose last_updated is old or missing."""
    out: list[tuple[Pickup, int | None]] = []
    for p in active_pickups(pickups_dir):
        age = p.age_days(today)
        if age is None or age > max_age_days:
            out.append((p, age))
    return out


def archive(path: str) -> str:
    """Move a pickup into its _archive/ sibling. Returns the new path."""
    parent = os.path.dirname(path)
    archive_dir = os.path.join(parent, "_archive")
    os.makedirs(archive_dir, exist_ok=True)
    dest = os.path.join(archive_dir, os.path.basename(path))
    if os.path.exists(dest):
        stem, ext = os.path.splitext(os.path.basename(path))
        n = 2
        while os.path.exists(dest):
            dest = os.path.join(archive_dir, f"{stem}-{n}{ext}")
            n += 1
    shutil.move(path, dest)
    return dest


def touch_last_updated(path: str, date: _dt.date | None = None) -> None:
    """Rewrite the pickup's last_updated frontmatter field to `date`."""
    stamp = (date or _dt.date.today()).isoformat()
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    new = re.sub(
        r"^last_updated:.*$", f"last_updated: {stamp}", text, count=1, flags=re.MULTILINE
    )
    if new == text and text.startswith("---"):
        new = text.replace("---\n", f"---\nlast_updated: {stamp}\n", 1)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(new)
