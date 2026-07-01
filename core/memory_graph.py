"""Related-link graph over memories: broken links, one-way links, clusters.

Edges come from two places:
  * `related:` frontmatter lists (filenames)
  * `[[wiki-links]]` in bodies (memory names, resolved to filenames)

Reciprocity is NOT synced at write time. The audit reports one-way links
(A links B, B does not link A) as proposals for human review only.
"""

from __future__ import annotations

from .memory import Memory


def _name_map(memories: list[Memory]) -> dict[str, str]:
    return {m.name: m.filename for m in memories if m.name}


def edges(memories: list[Memory]) -> dict[str, set[str]]:
    """Outbound link targets per memory filename (resolved where possible).

    Unresolvable wiki-link names are kept verbatim so broken_links() can
    report them.
    """
    names = _name_map(memories)
    out: dict[str, set[str]] = {}
    for m in memories:
        targets: set[str] = set()
        for r in m.related:
            targets.add(r if r.endswith(".md") else r + ".md")
        for w in m.wikilinks():
            targets.add(names.get(w, w))
        targets.discard(m.filename)
        out[m.filename] = targets
    return out


def broken_links(memories: list[Memory]) -> list[tuple[str, str]]:
    """(source filename, target) pairs whose target is not a known memory."""
    known = {m.filename for m in memories}
    bad: list[tuple[str, str]] = []
    for src, targets in edges(memories).items():
        for t in sorted(targets):
            if t not in known:
                bad.append((src, t))
    return bad


def one_way_links(memories: list[Memory]) -> list[tuple[str, str]]:
    """(a, b) pairs where a links b but b does not link a (both exist)."""
    known = {m.filename for m in memories}
    e = edges(memories)
    out: list[tuple[str, str]] = []
    for src in sorted(e):
        for t in sorted(e[src]):
            if t in known and src not in e.get(t, set()):
                out.append((src, t))
    return out


def connected_components(memories: list[Memory]) -> list[list[str]]:
    """Clusters of filenames linked in either direction (singletons included)."""
    known = {m.filename for m in memories}
    undirected: dict[str, set[str]] = {f: set() for f in known}
    for src, targets in edges(memories).items():
        for t in targets:
            if t in known:
                undirected[src].add(t)
                undirected[t].add(src)

    seen: set[str] = set()
    components: list[list[str]] = []
    for start in sorted(known):
        if start in seen:
            continue
        stack = [start]
        comp: list[str] = []
        while stack:
            node = stack.pop()
            if node in seen:
                continue
            seen.add(node)
            comp.append(node)
            stack.extend(undirected[node] - seen)
        components.append(sorted(comp))
    components.sort(key=lambda c: (-len(c), c[0]))
    return components
