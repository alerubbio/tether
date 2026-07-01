#!/usr/bin/env python3
"""Wire Tether session hooks into the runtime settings file by deep merge.

The settings file may carry load-bearing safety config (permission rules,
guardrail hooks, status line, model, theme). This script:
  * preserves every existing key untouched,
  * APPENDS to hook arrays rather than replacing them,
  * is idempotent (already-wired entries are not duplicated),
  * defaults to --diff; --apply writes after creating a timestamped backup.

Usage:
  wire_hooks.py --diff     show the unified diff, write nothing
  wire_hooks.py --apply    back up settings, then write the merged file
"""

import argparse
import copy
import difflib
import json
import os
import shutil
import sys
import time

STATE_HOME = os.environ.get("TETHER_HOME") or os.path.expanduser("~/.tether")
RUNTIME_DIR = os.environ.get("TETHER_RUNTIME") or os.path.join(
    os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"), "tether"
)
SETTINGS = os.path.join(RUNTIME_DIR, "settings.json")

HOOK_EVENTS = {
    "SessionStart": os.path.join(STATE_HOME, "hooks", "session_start.py"),
    "Stop": os.path.join(STATE_HOME, "hooks", "session_end.py"),
    "SessionEnd": os.path.join(STATE_HOME, "hooks", "session_end.py"),
}


def find_python() -> str:
    for cand in ("python3.13", "python3.12", "python3.11", "python3"):
        path = shutil.which(cand)
        if path:
            return path
    return "python3"


def merged_settings(settings: dict) -> dict:
    out = copy.deepcopy(settings)
    py = find_python()
    hooks = out.setdefault("hooks", {})
    for event, script in HOOK_EVENTS.items():
        entries = hooks.setdefault(event, [])
        if not isinstance(entries, list):
            print(f"refusing to touch hooks.{event}: not a list", file=sys.stderr)
            continue
        command = f"{py} {script}"
        already = any(
            script in (h.get("command") or "")
            for entry in entries
            if isinstance(entry, dict)
            for h in (entry.get("hooks") or [])
            if isinstance(h, dict)
        )
        if not already:
            entries.append({"hooks": [{"type": "command", "command": command}]})
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--diff", action="store_true", default=True)
    mode.add_argument("--apply", action="store_true")
    args = ap.parse_args()

    if os.path.isfile(SETTINGS):
        with open(SETTINGS, encoding="utf-8") as fh:
            before_text = fh.read()
        try:
            settings = json.loads(before_text)
        except json.JSONDecodeError as exc:
            print(f"settings file is not valid JSON ({exc}); fix it first",
                  file=sys.stderr)
            return 1
    else:
        before_text = "{}\n"
        settings = {}

    after = merged_settings(settings)
    after_text = json.dumps(after, indent=2, ensure_ascii=False) + "\n"

    if json.loads(before_text) == after:
        print("already wired — nothing to change")
        return 0

    diff = difflib.unified_diff(
        before_text.splitlines(keepends=True),
        after_text.splitlines(keepends=True),
        fromfile="settings.json (current)",
        tofile="settings.json (merged)",
    )
    sys.stdout.writelines(diff)

    if not args.apply:
        print("\n--diff mode: nothing written. Re-run with --apply to write.")
        return 0

    backup = f"{SETTINGS}.bak-{time.strftime('%Y%m%d-%H%M%S')}"
    if os.path.isfile(SETTINGS):
        shutil.copy2(SETTINGS, backup)
        print(f"\nbackup: {backup}")
    os.makedirs(os.path.dirname(SETTINGS), exist_ok=True)
    with open(SETTINGS, "w", encoding="utf-8") as fh:
        fh.write(after_text)
    print(f"written: {SETTINGS}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
