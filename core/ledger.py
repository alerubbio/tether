"""Append-only session-event ledger (JSONL, one event per line).

Event shape:
    {"ts": "<UTC ISO 8601>", "event": "session_start|session_end|handoff",
     "session_id": "...", "workspace": "...",
     "project": "...?", "pickup_path": "...?"}

Boot reads the ledger to warn about other currently-active sessions
(a session_start without a matching session_end). Audits compute handoff
coverage: sessions that ended after meaningful work (duration heuristic)
without a handoff event get flagged.
"""

from __future__ import annotations

import datetime as _dt
import json
import os

VALID_EVENTS = {"session_start", "session_end", "handoff"}
DEFAULT_MEANINGFUL_MINUTES = 10


def utc_now_iso() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def append_event(ledger_path: str, event: dict) -> dict:
    """Validate and append one event; returns the event as written."""
    kind = event.get("event")
    if kind not in VALID_EVENTS:
        raise ValueError(f"unknown event type: {kind!r}")
    if not event.get("session_id"):
        raise ValueError("event requires a session_id")
    record = {"ts": event.get("ts") or utc_now_iso(), **event}
    record.setdefault("workspace", "default")
    os.makedirs(os.path.dirname(ledger_path), exist_ok=True)
    with open(ledger_path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")
    return record


def read_events(ledger_path: str) -> tuple[list[dict], int]:
    """Returns (events, malformed_line_count)."""
    events: list[dict] = []
    malformed = 0
    if not os.path.isfile(ledger_path):
        return events, malformed
    with open(ledger_path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                malformed += 1
                continue
            if isinstance(obj, dict):
                events.append(obj)
            else:
                malformed += 1
    return events, malformed


def _parse_ts(ts: str) -> _dt.datetime | None:
    try:
        return _dt.datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return None


def active_sessions(events: list[dict]) -> list[dict]:
    """session_start events whose session_id has no later session_end."""
    last_start: dict[str, dict] = {}
    ended: set[str] = set()
    for ev in events:
        sid = ev.get("session_id")
        if not sid:
            continue
        if ev.get("event") == "session_start":
            last_start[sid] = ev
            ended.discard(sid)
        elif ev.get("event") == "session_end":
            ended.add(sid)
    return [ev for sid, ev in sorted(last_start.items()) if sid not in ended]


def handoff_coverage(
    events: list[dict],
    meaningful_minutes: int = DEFAULT_MEANINGFUL_MINUTES,
) -> dict:
    """Coverage of ended sessions by handoff events.

    A session counts as "meaningful" when its start→end span is at least
    meaningful_minutes. Meaningful sessions with no handoff event between
    start and end are flagged.
    """
    starts: dict[str, dict] = {}
    handoffs: dict[str, bool] = {}
    sessions: list[dict] = []

    for ev in events:
        sid = ev.get("session_id")
        if not sid:
            continue
        kind = ev.get("event")
        if kind == "session_start":
            starts[sid] = ev
            handoffs[sid] = False
        elif kind == "handoff":
            handoffs[sid] = True
        elif kind == "session_end" and sid in starts:
            start_ts = _parse_ts(starts[sid].get("ts", ""))
            end_ts = _parse_ts(ev.get("ts", ""))
            minutes = None
            if start_ts and end_ts:
                minutes = (end_ts - start_ts).total_seconds() / 60
            sessions.append(
                {
                    "session_id": sid,
                    "minutes": minutes,
                    "handoff": handoffs.get(sid, False),
                    "meaningful": minutes is not None
                    and minutes >= meaningful_minutes,
                }
            )
            del starts[sid]

    meaningful = [s for s in sessions if s["meaningful"]]
    flagged = [s for s in meaningful if not s["handoff"]]
    return {
        "ended_sessions": len(sessions),
        "meaningful_sessions": len(meaningful),
        "covered": len(meaningful) - len(flagged),
        "flagged": flagged,
    }
