"""Load, parse, grep, and rank file-per-fact memories.

Memory format (markdown with a minimal YAML-subset frontmatter):

    ---
    name: short-kebab-slug
    description: one-line summary used for recall relevance ranking
    metadata:
      type: user | feedback | project | reference
    related: [other_file.md, another_file.md]
    last_verified: YYYY-MM-DD
    reinforced: 0
    ---

    The fact body. May inline-link other memories with [[their-name]].

The frontmatter parser intentionally supports only this subset: scalar
keys, one level of nested mapping, inline `[a, b]` lists, and `- item`
block lists. It is not a general YAML parser.
"""

from __future__ import annotations

import datetime as _dt
import os
import re
from dataclasses import dataclass, field

WIKILINK_RE = re.compile(r"\[\[([^\]\n]+)\]\]")

# Files inside the memory dir that are indexes, not memories.
NON_MEMORY_FILES = {"MEMORY.md", "MEMORY-INDEX.json"}


# ---------------------------------------------------------------- parsing

def parse_frontmatter(text: str) -> tuple[dict, str]:
    """Split a document into (metadata dict, body).

    Returns ({}, text) when no frontmatter fence is present.
    """
    if not text.startswith("---"):
        return {}, text
    lines = text.splitlines()
    end = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end = i
            break
    if end is None:
        return {}, text
    meta = _parse_block(lines[1:end])
    body = "\n".join(lines[end + 1:]).lstrip("\n")
    return meta, body


def _parse_scalar(raw: str):
    s = raw.strip().strip('"').strip("'")
    if s.lower() in ("true", "false"):
        return s.lower() == "true"
    try:
        return int(s)
    except ValueError:
        return s


def _parse_inline_list(raw: str) -> list:
    inner = raw.strip()[1:-1]
    if not inner.strip():
        return []
    return [_parse_scalar(part) for part in inner.split(",")]


def _parse_block(lines: list[str]) -> dict:
    """Parse the supported YAML subset (see module docstring)."""
    root: dict = {}
    # stack of (key_indent, container): children of a key at indent i must
    # be indented deeper than i.
    stack: list[tuple[int, dict]] = [(-1, root)]
    # (container, key, key_indent) of the most recent valueless key, so a
    # following "- item" block attaches as a list on that key.
    pending: tuple[dict, str, int] | None = None

    for raw in lines:
        if not raw.strip() or raw.strip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        stripped = raw.strip()

        if stripped.startswith("- "):
            if pending is not None and indent > pending[2]:
                container, key, _ = pending
                value = container.get(key)
                if not isinstance(value, list):
                    value = []
                    container[key] = value
                value.append(_parse_scalar(stripped[2:]))
            continue

        if ":" not in stripped:
            continue

        while len(stack) > 1 and indent <= stack[-1][0]:
            stack.pop()
        container = stack[-1][1]

        key, _, value = stripped.partition(":")
        key = key.strip()
        value = value.strip()

        if not value:
            child: dict = {}
            container[key] = child
            stack.append((indent, child))
            pending = (container, key, indent)
        elif value.startswith("[") and value.endswith("]"):
            container[key] = _parse_inline_list(value)
            pending = None
        else:
            container[key] = _parse_scalar(value)
            pending = None

    _collapse_empty_dicts(root)
    return root


def _collapse_empty_dicts(d: dict) -> None:
    # A valueless key that never received nested content parses as {};
    # for this schema an empty value is more useful as an empty list.
    for k, v in list(d.items()):
        if isinstance(v, dict):
            if not v:
                d[k] = []
            else:
                _collapse_empty_dicts(v)


# ---------------------------------------------------------------- model

@dataclass
class Memory:
    path: str
    name: str = ""
    description: str = ""
    mtype: str = ""
    related: list = field(default_factory=list)
    last_verified: str = ""
    reinforced: int = 0
    body: str = ""

    @property
    def filename(self) -> str:
        return os.path.basename(self.path)

    def wikilinks(self) -> list[str]:
        return WIKILINK_RE.findall(self.body)

    def age_days(self, today: _dt.date | None = None) -> int | None:
        if not self.last_verified:
            return None
        try:
            stamp = _dt.date.fromisoformat(str(self.last_verified))
        except ValueError:
            return None
        return ((today or _dt.date.today()) - stamp).days


def load_memory(path: str) -> Memory:
    with open(path, encoding="utf-8") as fh:
        meta, body = parse_frontmatter(fh.read())
    metadata = meta.get("metadata") or {}
    if not isinstance(metadata, dict):
        metadata = {}

    def _field(key, default=None):
        # Prefer top-level frontmatter, fall back to metadata.<key>. The harness
        # auto-memory layer nests type/related/last_verified/reinforced under
        # metadata:, so we read both shapes rather than only the top level.
        val = meta.get(key)
        return metadata.get(key, default) if val is None else val

    mtype = str(_field("type", "") or "")
    related = _field("related") or []
    if not isinstance(related, list):
        related = [related]
    reinforced = _field("reinforced", 0)
    if not isinstance(reinforced, int):
        reinforced = 0
    return Memory(
        path=path,
        name=str(meta.get("name", "") or ""),
        description=str(meta.get("description", "") or ""),
        mtype=mtype,
        related=[str(r) for r in related],
        last_verified=str(_field("last_verified", "") or ""),
        reinforced=reinforced,
        body=body,
    )


def load_memories(memory_dir: str) -> list[Memory]:
    out: list[Memory] = []
    if not os.path.isdir(memory_dir):
        return out
    for entry in sorted(os.listdir(memory_dir)):
        if entry in NON_MEMORY_FILES or not entry.endswith(".md"):
            continue
        full = os.path.join(memory_dir, entry)
        if os.path.isfile(full):
            try:
                out.append(load_memory(full))
            except (OSError, UnicodeDecodeError):
                continue
    return out


# ---------------------------------------------------------------- grep

def grep(
    pattern: str,
    memory_dir: str,
    pickups_dir: str | None = None,
    ignore_case: bool = True,
) -> list[tuple[str, int, str]]:
    """Regex search across memories (and optionally pickups).

    Returns (path, 1-based line number, line) tuples.
    """
    flags = re.IGNORECASE if ignore_case else 0
    rx = re.compile(pattern, flags)
    hits: list[tuple[str, int, str]] = []
    roots = [memory_dir]
    if pickups_dir:
        roots.append(pickups_dir)
    for root in roots:
        if not os.path.isdir(root):
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d != "_archive"]
            for fn in sorted(filenames):
                if not fn.endswith(".md") or fn in NON_MEMORY_FILES:
                    continue
                full = os.path.join(dirpath, fn)
                try:
                    with open(full, encoding="utf-8") as fh:
                        for no, line in enumerate(fh, 1):
                            if rx.search(line):
                                hits.append((full, no, line.rstrip("\n")))
                except (OSError, UnicodeDecodeError):
                    continue
    return hits


# ---------------------------------------------------------------- recall

def rank_memories(
    memories: list[Memory],
    topic: str,
    today: _dt.date | None = None,
    neighbor_factor: float = 0.3,
) -> list[tuple[float, Memory]]:
    """Rank memories for a recall query.

    Blends term relevance (name > description > body) with freshness
    (recent last_verified) and reinforcement count, then traverses one
    hop of related: links to surface neighbors of strong hits.
    """
    terms = [t for t in re.split(r"\W+", topic.lower()) if t]
    if not terms:
        return []

    scored: dict[str, float] = {}
    by_file = {m.filename: m for m in memories}
    by_name = {m.name: m for m in memories if m.name}

    for m in memories:
        base = 0.0
        name_l = m.name.lower()
        desc_l = m.description.lower()
        body_l = m.body.lower()
        for t in terms:
            base += 3.0 * name_l.count(t)
            base += 2.0 * desc_l.count(t)
            base += 1.0 * min(body_l.count(t), 5)  # cap body spam
        if base <= 0:
            continue
        age = m.age_days(today)
        if age is not None:
            if age <= 30:
                base *= 1.5
            elif age <= 180:
                base *= 1.2
        base += 0.5 * min(m.reinforced, 5)
        scored[m.filename] = base

    # one hop of related links from direct hits
    for fname, score in list(scored.items()):
        m = by_file.get(fname)
        if m is None:
            continue
        neighbors = list(m.related) + [
            n + ".md" if not n.endswith(".md") else n for n in m.wikilinks()
        ]
        for target in neighbors:
            nb = by_file.get(target) or by_name.get(target.removesuffix(".md"))
            if nb is None:
                continue
            bonus = score * neighbor_factor
            if scored.get(nb.filename, 0.0) < bonus:
                scored[nb.filename] = max(scored.get(nb.filename, 0.0), bonus)

    ranked = [(s, by_file[f]) for f, s in scored.items() if f in by_file]
    ranked.sort(key=lambda pair: (-pair[0], pair[1].filename))
    return ranked
