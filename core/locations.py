"""Resolve Tether state-home paths.

The state home defaults to ~/.tether and can be overridden with the
TETHER_HOME environment variable (used by tests and portable installs).
"""

from __future__ import annotations

import os


def state_home() -> str:
    return os.environ.get("TETHER_HOME") or os.path.expanduser("~/.tether")


def paths(home: str | None = None) -> dict:
    h = home or state_home()
    return {
        "home": h,
        "memory": os.path.join(h, "state", "workspaces", "default", "memory"),
        "rules": os.path.join(h, "state", "workspaces", "default", "rules"),
        "pickups": os.path.join(h, "notes", "workspaces", "default", "pickups"),
        "pickups_archive": os.path.join(
            h, "notes", "workspaces", "default", "pickups", "_archive"
        ),
        "longform": os.path.join(h, "notes", "workspaces", "default", "longform"),
        "ledger": os.path.join(h, "ledger", "events.jsonl"),
        "core": os.path.join(h, "core"),
        "hooks": os.path.join(h, "hooks"),
        "jobs": os.path.join(h, "jobs"),
        "bin": os.path.join(h, "bin"),
        "manifest": os.path.join(h, "install.json"),
    }


def memory_index_md(home: str | None = None) -> str:
    return os.path.join(paths(home)["memory"], "MEMORY.md")


def memory_index_json(home: str | None = None) -> str:
    return os.path.join(paths(home)["memory"], "MEMORY-INDEX.json")
