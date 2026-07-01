---
name: memory-index
description: Regenerate MEMORY-INDEX.json clusters from related-link components and backfill missing freshness fields on memories.
---

## Neutral Contract

- **Command ID:** tether.memory-index
- **Aliases:** reindex
- **Mode:** write
- **Requires:** fs.read, fs.write, proc.exec
- **Side effects:** rewrites MEMORY-INDEX.json; may edit memory
  frontmatter (freshness backfill) with approval

## Triggers

- Memories were added, merged, or relinked since the last index run.
- Boot reports the index missing, unreadable, or visibly out of date.
- After a memory-audit applied structural fixes.

## Inputs

- None required.

## Stop Conditions

- MEMORY-INDEX.json rewritten and the drift report reviewed. MEMORY.md is
  curated by hand — regenerate it only on explicit request
  (`--write-memory-md`), since regeneration discards hand-tuned hooks.
- Freshness backfill proposals presented; apply only what's approved.

## Logical Capabilities

- `proc.exec` — run `tether index` (regenerates the JSON, reports drift).
- `fs.write` — backfill `last_verified` on memories whose fact was
  verified this session but never stamped.

If a capability is unavailable in this runtime, say which one is missing
and continue with the deterministic local path where possible (the JSON
is derived purely from the memory files; it can be authored manually).

## Judgment

- The JSON index is a derived artifact — never hand-edit it to "fix" a
  finding; fix the memory files and regenerate.
- Backfill `last_verified` only when there is a real verification event to
  stamp (you checked the live source today). Backfilling with guessed
  dates poisons staleness detection permanently.
- Cluster headers come from the most-linked member; if a header reads
  wrong, the fix is better `name:` slugs or better links, not a manual
  override.
- Drift in MEMORY.md (file on disk missing from the index, or vice versa)
  usually means a memory was written without updating the index line —
  propose the missing one-liner, keeping it under the 200-char line cap.

## Adapter Notes

- Keep MEMORY.md as the human-curated surface this runtime auto-loads;
  the JSON exists so boot can summarize without re-reading every file.

<!-- Source: skills/memory-index/SKILL.md — edit the source and reinstall; installed copies are overwritten. -->
