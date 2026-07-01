"""Skill registry, structure audit, and scrub scan.

A skill is a folder containing SKILL.md (+ optional helpers/, references/)
and a capability.json. SKILL.md must carry YAML frontmatter with `name`
and a `description` of at least 40 chars, followed by the contract
sections in REQUIRED_SECTIONS order.

The scrub scan looks for secret-shaped strings and machine-absolute user
paths. Pattern strings are assembled by concatenation so this source file
never contains a literal that would trip the scan itself.
"""

from __future__ import annotations

import json
import os
import re

from .memory import parse_frontmatter

REQUIRED_SECTIONS = [
    "## Neutral Contract",
    "## Triggers",
    "## Inputs",
    "## Stop Conditions",
    "## Logical Capabilities",
    "## Judgment",
    "## Adapter Notes",
]

MIN_DESCRIPTION_LEN = 40

# Secret-shaped patterns. Prefixes are split so this file can't self-match.
_AWS = "AK" + "IA"
_OPENAI_STYLE = "sk" + "-"
_GH_TOKEN = "gh" + "p_"
_SLACKISH = "xo" + "x"
_PEM = "-----BEGIN " + "PRIVATE KEY-----"
_PEM_ANY = r"-----BEGIN [A-Z ]*" + "PRIVATE KEY-----"
_MAC_HOME = "/Us" + "ers/"
_LINUX_HOME = "/ho" + "me/"

SCRUB_PATTERNS: dict[str, str] = {
    "aws-access-key": _AWS + r"[0-9A-Z]{16}",
    "api-key-token": r"\b" + _OPENAI_STYLE + r"[A-Za-z0-9_\-]{20,}",
    "github-token": _GH_TOKEN + r"[A-Za-z0-9]{36}",
    "chat-app-token": r"\b" + _SLACKISH + r"[bap]-[A-Za-z0-9\-]{10,}",
    "private-key-block": _PEM_ANY,
    "assignment-secret": (
        r"(?i)\b(api[_-]?key|secret|token|passw(or)?d)\b\s*[:=]\s*"
        r"['\"][A-Za-z0-9_\-/+]{16,}['\"]"
    ),
    "mac-absolute-home": _MAC_HOME + r"[A-Za-z0-9._\-]+",
    "linux-absolute-home": _LINUX_HOME + r"[A-Za-z0-9._\-]+",
}

SCAN_EXTENSIONS = {".md", ".json", ".py", ".sh", ".yml", ".yaml", ".txt", ""}


def scrub_scan(text: str) -> list[tuple[str, str]]:
    """Returns (pattern name, matched snippet) pairs found in text."""
    hits: list[tuple[str, str]] = []
    for label, pattern in SCRUB_PATTERNS.items():
        for match in re.finditer(pattern, text):
            snippet = match.group(0)
            if len(snippet) > 60:
                snippet = snippet[:57] + "..."
            hits.append((label, snippet))
    return hits


def scan_tree(root: str, exclude_dirs: tuple = (".git", "__pycache__")) -> list[dict]:
    """Scrub-scan every text file under root."""
    findings: list[dict] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in exclude_dirs]
        for fn in sorted(filenames):
            ext = os.path.splitext(fn)[1]
            if ext not in SCAN_EXTENSIONS:
                continue
            full = os.path.join(dirpath, fn)
            try:
                with open(full, encoding="utf-8") as fh:
                    text = fh.read()
            except (OSError, UnicodeDecodeError):
                continue
            for label, snippet in scrub_scan(text):
                findings.append(
                    {"file": os.path.relpath(full, root), "pattern": label,
                     "snippet": snippet}
                )
    return findings


# ---------------------------------------------------------------- registry

def discover_skills(skills_dir: str) -> list[str]:
    """Paths of skill folders (those containing SKILL.md)."""
    out: list[str] = []
    if not os.path.isdir(skills_dir):
        return out
    for entry in sorted(os.listdir(skills_dir)):
        full = os.path.join(skills_dir, entry)
        if os.path.isdir(full) and os.path.isfile(os.path.join(full, "SKILL.md")):
            out.append(full)
    return out


def audit_skill(skill_dir: str) -> list[str]:
    """Structure issues for one skill folder (empty list = clean)."""
    issues: list[str] = []
    folder = os.path.basename(skill_dir)
    skill_md = os.path.join(skill_dir, "SKILL.md")

    try:
        with open(skill_md, encoding="utf-8") as fh:
            text = fh.read()
    except OSError:
        return [f"{folder}: SKILL.md missing or unreadable"]

    meta, body = parse_frontmatter(text)
    name = str(meta.get("name", "") or "")
    description = str(meta.get("description", "") or "")
    if not meta:
        issues.append(f"{folder}: SKILL.md has no frontmatter")
    if not name:
        issues.append(f"{folder}: frontmatter missing `name`")
    elif name != folder:
        issues.append(f"{folder}: frontmatter name {name!r} != folder name")
    if len(description) < MIN_DESCRIPTION_LEN:
        issues.append(
            f"{folder}: description is {len(description)} chars "
            f"(minimum {MIN_DESCRIPTION_LEN})"
        )

    positions = []
    for section in REQUIRED_SECTIONS:
        idx = body.find(section)
        if idx == -1:
            issues.append(f"{folder}: missing section {section!r}")
        positions.append(idx)
    present = [p for p in positions if p != -1]
    if present != sorted(present):
        issues.append(f"{folder}: contract sections out of order")

    cap_path = os.path.join(skill_dir, "capability.json")
    if not os.path.isfile(cap_path):
        issues.append(f"{folder}: capability.json missing")
    else:
        try:
            with open(cap_path, encoding="utf-8") as fh:
                cap = json.load(fh)
            for key in ("id", "mode", "requires"):
                if key not in cap:
                    issues.append(f"{folder}: capability.json missing {key!r}")
            if cap.get("mode") not in ("read", "write"):
                issues.append(f"{folder}: capability.json mode must be read|write")
        except json.JSONDecodeError as exc:
            issues.append(f"{folder}: capability.json invalid JSON ({exc})")

    for label, snippet in scrub_scan(text):
        issues.append(f"{folder}: scrub hit [{label}] {snippet!r}")
    return issues


def audit_all(skills_dir: str) -> dict:
    results = {}
    for skill_dir in discover_skills(skills_dir):
        results[os.path.basename(skill_dir)] = audit_skill(skill_dir)
    return results
