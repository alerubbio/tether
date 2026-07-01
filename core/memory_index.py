"""MEMORY.md and MEMORY-INDEX.json generation and validation.

MEMORY.md is the human-curated one-liner index loaded into context every
session. Hard discipline:
  * each line under LINE_MAX (200) chars
  * whole file under SIZE_CAP (24KB) — oversize means truncation at load
The validators warn when approaching the cap (WARN_RATIO of SIZE_CAP).

MEMORY-INDEX.json is generated: clusters of related memories with headers
and freshness fields, so boot context stays compact.
"""

from __future__ import annotations

import datetime as _dt
import json

from .memory import Memory
from . import memory_graph

LINE_MAX = 200
SIZE_CAP = 24 * 1024
WARN_RATIO = 0.8


def _title(m: Memory) -> str:
    slug = m.name or m.filename.removesuffix(".md")
    return slug.replace("-", " ").replace("_", " ").strip().title()


def generate_memory_md(memories: list[Memory]) -> str:
    lines = [f"- [{_title(m)}]({m.filename}) — {m.description}".rstrip(" —")
             for m in sorted(memories, key=lambda m: m.filename)]
    return "\n".join(lines) + ("\n" if lines else "")


def validate_memory_md(text: str) -> dict:
    """Returns {size, errors: [...], warnings: [...]} for an index body."""
    errors: list[str] = []
    warnings: list[str] = []
    size = len(text.encode("utf-8"))
    if size > SIZE_CAP:
        errors.append(
            f"MEMORY.md is {size} bytes — over the {SIZE_CAP} byte cap; "
            "it will be truncated at session load. Trim hooks or split facts."
        )
    elif size > SIZE_CAP * WARN_RATIO:
        warnings.append(
            f"MEMORY.md is {size} bytes — over {int(WARN_RATIO * 100)}% of "
            f"the {SIZE_CAP} byte cap. Start trimming."
        )
    for no, line in enumerate(text.splitlines(), 1):
        if len(line) >= LINE_MAX:
            warnings.append(
                f"line {no} is {len(line)} chars (cap {LINE_MAX}): {line[:60]}…"
            )
    return {"size": size, "errors": errors, "warnings": warnings}


def index_drift(memory_md_text: str, memories: list[Memory]) -> dict:
    """Compare files referenced in MEMORY.md vs memories on disk."""
    import re

    referenced = set(re.findall(r"\]\(([^)]+\.md)\)", memory_md_text))
    on_disk = {m.filename for m in memories}
    return {
        "missing_from_index": sorted(on_disk - referenced),
        "missing_from_disk": sorted(referenced - on_disk),
    }


def _freshness(members: list[Memory]) -> dict:
    stamps = sorted(m.last_verified for m in members if m.last_verified)
    return {
        "freshest": stamps[-1] if stamps else None,
        "stalest": stamps[0] if stamps else None,
        "unstamped": sum(1 for m in members if not m.last_verified),
    }


def _cluster_header(members: list[Memory]) -> str:
    # The most-linked member names the cluster; ties break alphabetically.
    ranked = sorted(
        members,
        key=lambda m: (-(len(m.related) + len(m.wikilinks())), m.filename),
    )
    return ranked[0].name or ranked[0].filename.removesuffix(".md")


def generate_index_json(
    memories: list[Memory], generated: str | None = None
) -> dict:
    by_file = {m.filename: m for m in memories}
    components = memory_graph.connected_components(memories)
    clusters = []
    singletons = []
    for comp in components:
        members = [by_file[f] for f in comp]
        entry_members = [
            {
                "file": m.filename,
                "name": m.name,
                "type": m.mtype,
                "description": m.description,
                "last_verified": m.last_verified or None,
                "reinforced": m.reinforced,
            }
            for m in members
        ]
        if len(comp) == 1:
            singletons.extend(entry_members)
            continue
        clusters.append(
            {
                "header": _cluster_header(members),
                "size": len(members),
                **_freshness(members),
                "members": entry_members,
            }
        )
    return {
        "generated": generated
        or _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "memory_count": len(memories),
        "clusters": clusters,
        "singletons": singletons,
    }


def write_index_json(path: str, index: dict) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(index, fh, indent=2, ensure_ascii=False)
        fh.write("\n")


def load_index_json(path: str) -> dict:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)
