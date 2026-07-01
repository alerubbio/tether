---
name: recall
description: Ranked retrieval across memories and pickups when the filename or source of truth for a fact is not already obvious.
---

## Neutral Contract

- **Command ID:** tether.recall
- **Aliases:** find, remember
- **Mode:** read
- **Requires:** fs.read, proc.exec
- **Side effects:** none

## Triggers

- The user asks "what do we know about X" or "did I write this down?"
- A task needs a stored fact and the memory filename isn't obvious.
- Boot was run with a topic and the user wants to go deeper.

## Inputs

- A topic phrase. Multi-word is better than single-word — ranking blends
  term hits across name, description, and body.

## Stop Conditions

- Top results presented with descriptions and freshness stamps. Open the
  full memory files only for the entries the user picks (or the clear
  single best hit).
- Zero hits: say so plainly and suggest 1–2 reworded queries. Do not pad
  the answer with guesses presented as recalled facts.

## Logical Capabilities

- `proc.exec` — run `tether recall <topic>` for blended ranking (term
  relevance × freshness × reinforcement, plus one hop of related links).
- `fs.read` — open the winning memory/pickup files for full content.

If a capability is unavailable in this runtime, say which one is missing
and continue with the deterministic local path where possible (e.g., grep
the memory directory and scan MEMORY.md descriptions by hand).

## Judgment

- Memory is a point-in-time snapshot. Before acting on a recalled fact,
  check `last_verified` — if it's old or absent, verify against the live
  source first and say you're doing so.
- A recalled memory that proves still true deserves a `reinforced` bump
  and a fresh `last_verified` stamp; one that proves wrong should be
  corrected or deleted, never left to mislead the next recall.
- Neighbors surfaced via related-links are context, not answers — label
  them as such ("linked from your top hit").
- Pickup hits answer "where was this work left", memory hits answer "what
  is true". Don't blur the two in the summary.

## Adapter Notes

- MEMORY.md is already in context in this runtime; recall earns its keep
  on body-text matches, freshness ranking, and link traversal that the
  one-line index can't provide.

<!-- Source: skills/recall/SKILL.md — edit the source and reinstall; installed copies are overwritten. -->
