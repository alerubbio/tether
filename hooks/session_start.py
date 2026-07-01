#!/usr/bin/env python3
"""SessionStart hook: append a session_start ledger event and emit a
compact boot block (index tier summary, active pickups, ledger warnings).

Must never break a session: every failure path swallows the error and
exits 0.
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
    sys.exit(0)  # no suitable interpreter — stay silent, never break boot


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
        from core import ledger, locations, memory, memory_index, pickups
    except ImportError:
        return 0

    paths = locations.paths(home)
    lines = []

    try:
        events, _ = ledger.read_events(paths["ledger"])
        already = any(
            ev.get("session_id") == session_id
            and ev.get("event") == "session_start"
            for ev in events
        )
        if not already:
            ledger.append_event(
                paths["ledger"],
                {"event": "session_start", "session_id": session_id,
                 "workspace": "default"},
            )
        others = [
            ev for ev in ledger.active_sessions(events)
            if ev.get("session_id") != session_id
        ]
        if others:
            lines.append(
                f"⚠ {len(others)} other session(s) look active — "
                "beware parallel writes to pickups/memory."
            )
    except (OSError, ValueError):
        pass

    try:
        idx_path = locations.memory_index_json(home)
        if os.path.isfile(idx_path):
            idx = memory_index.load_index_json(idx_path)
            tiers = [
                f"{c['header']} ({c['size']})" for c in idx.get("clusters", [])
            ]
            singles = len(idx.get("singletons", []))
            if singles:
                tiers.append(f"standalone ({singles})")
            if tiers:
                lines.append(
                    f"Memory ({idx.get('memory_count', '?')} facts): "
                    + ", ".join(tiers)
                )
        else:
            count = len(memory.load_memories(paths["memory"]))
            if count:
                lines.append(f"Memory: {count} facts (no index — run the "
                             "memory-index skill)")
    except (OSError, ValueError, KeyError):
        pass

    try:
        active = pickups.active_pickups(paths["pickups"])
        if active:
            items = ", ".join(
                f"{p.name or p.filename} [{p.status or '?'}, "
                f"{p.last_updated or 'unstamped'}]"
                for p in active
            )
            lines.append(f"Active pickups: {items}")
            lines.append("Open threads in pickups are write-time hypotheses "
                         "— re-verify upstream before acting.")
    except OSError:
        pass

    if lines:
        print("[tether boot] " + "\n".join(lines))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:  # noqa: BLE001 — hooks must never break a session
        sys.exit(0)
