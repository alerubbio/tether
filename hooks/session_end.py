#!/usr/bin/env python3
"""Stop/SessionEnd hook: append a session_end ledger event.

Idempotent per session: if the session's latest ledger event is already
session_end, nothing is appended (the Stop hook can fire many times per
session). Must never break a session — all failures exit 0.
"""

import json
import os
import shutil
import sys

if sys.version_info < (3, 11):
    for _cand in ("python3.13", "python3.12", "python3.11"):
        _path = shutil.which(_cand)
        if _path:
            os.execv(_path, [_path] + sys.argv)
    sys.exit(0)


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        payload = {}
    session_id = payload.get("session_id") or "unknown"

    here = os.path.dirname(os.path.realpath(__file__))
    home = os.path.dirname(here)
    sys.path.insert(0, home)
    try:
        from core import ledger, locations
    except ImportError:
        return 0

    ledger_path = locations.paths(home)["ledger"]
    try:
        events, _ = ledger.read_events(ledger_path)
        for ev in reversed(events):
            if ev.get("session_id") == session_id:
                if ev.get("event") == "session_end":
                    return 0  # already closed
                break
        ledger.append_event(
            ledger_path,
            {"event": "session_end", "session_id": session_id,
             "workspace": "default"},
        )
    except (OSError, ValueError):
        pass
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:  # noqa: BLE001 — hooks must never break a session
        sys.exit(0)
