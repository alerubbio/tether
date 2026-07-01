"""Staleness candidates: last_verified age weighed against reinforcement.

Memory is a point-in-time snapshot. A fact verified long ago and never
re-confirmed is a trim/re-verify candidate; reinforcement extends its
allowance (each reinforcement multiplies the tolerated age).
"""

from __future__ import annotations

import datetime as _dt

from .memory import Memory

DEFAULT_MAX_AGE_DAYS = 180


def staleness_report(
    memories: list[Memory],
    today: _dt.date | None = None,
    max_age_days: int = DEFAULT_MAX_AGE_DAYS,
) -> dict:
    """Returns {stale: [(filename, age_days, reinforced)], unstamped: [...]}.

    A memory is stale when age / (1 + reinforced) exceeds max_age_days.
    Memories with no last_verified at all are listed separately as
    unstamped — they can't be aged, which is its own hygiene problem.
    """
    today = today or _dt.date.today()
    stale: list[tuple[str, int, int]] = []
    unstamped: list[str] = []
    for m in memories:
        age = m.age_days(today)
        if age is None:
            unstamped.append(m.filename)
            continue
        if age / (1 + max(m.reinforced, 0)) > max_age_days:
            stale.append((m.filename, age, m.reinforced))
    stale.sort(key=lambda t: -t[1])
    return {"stale": stale, "unstamped": sorted(unstamped)}
