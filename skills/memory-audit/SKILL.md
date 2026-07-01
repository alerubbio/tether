---
name: memory-audit
description: Audit the memory store for stale entries, broken and one-way links, index drift against files on disk, and index size-cap risk.
---

## Neutral Contract

- **Command ID:** tether.memory-audit
- **Aliases:** audit-memory
- **Mode:** write
- **Requires:** fs.read, fs.write, proc.exec
- **Side effects:** edits memory files only after per-item human approval

## Triggers

- Periodic hygiene (weekly is a good default cadence).
- Boot or doctor warned about index size, drift, or broken links.
- After a burst of memory-writing sessions.

## Inputs

- None required. Optional: a scope hint ("just check links").

## Stop Conditions

- Findings presented and approved fixes applied. Every deletion,
  reciprocal-link addition, and stale-entry removal needs explicit
  per-item approval — never batch-apply silently.
- If the store is empty or near-empty, say so and stop; don't manufacture
  findings.

## Logical Capabilities

- `proc.exec` — run `tether audit` for the deterministic findings list.
- `fs.read` / `fs.write` — inspect flagged memories; apply approved fixes.

If a capability is unavailable in this runtime, say which one is missing
and continue with the deterministic local path where possible (e.g., walk
the memory dir and check `related:` targets by hand).

## Judgment

- One fact per file is the prime rule: a file making several claims should
  be split; two files making the same claim should be merged (keep the
  fresher, carry over `reinforced`).
- Update or delete rather than duplicate. A correction belongs in the
  existing file with a new `last_verified`, not in a new file beside it.
- Stale ≠ wrong. An old `last_verified` means "re-verify against the live
  source", not "delete". Propose deletion only when the fact is
  superseded, disproven, or about something that no longer exists.
- A fact should cite where it came from; flag memories with no source.
- One-way links: propose reciprocals for human review only — reciprocity
  is deliberately not synced at write time, and some links are correctly
  one-directional (a niche fact pointing to a hub).
- `related:` links should be cross-cluster bridges chosen from the index,
  never forced; 2–4 per memory. Flag link-spam (every memory linking
  every sibling in its cluster) as noise, not health.
- Treat the MEMORY.md size cap as a budget: when near it, the fix is
  tighter hooks and merged near-duplicates, not deleting good facts.

## Adapter Notes

- The store audited here is the same one this runtime's auto-memory
  writes; fixes must preserve the documented frontmatter format exactly
  or auto-memory and the audit will disagree about the file.

<!-- Source: skills/memory-audit/SKILL.md — edit the source and reinstall; installed copies are overwritten. -->
