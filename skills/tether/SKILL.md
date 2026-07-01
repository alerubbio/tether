---
name: tether
description: Session boot — load deterministic context from the memory index tiers, active pickups, and ledger warnings, with optional topic recall.
---

## Neutral Contract

- **Command ID:** tether.boot
- **Aliases:** boot, start
- **Mode:** read
- **Requires:** fs.read, proc.exec
- **Side effects:** none (the session_start ledger event is appended by the
  runtime hook, not by this skill)

## Triggers

- The user types the boot command at the start of a session.
- A new session begins on work that has prior pickups or memories.
- The user asks "where were we" or "catch me up" with no specific topic.

## Inputs

- Optional: a topic argument. If present, run a recall for it after the
  standard boot summary.

## Stop Conditions

- Boot output delivered (index tiers + pickups + ledger warnings). Do not
  start acting on any pickup's next steps unless the user asks.
- If the state home is missing or the memory symlink is broken, report it,
  suggest `tether doctor`, and stop — do not scaffold directories yourself.

## Logical Capabilities

- `proc.exec` — run `tether boot [topic]` and relay its output.
- `fs.read` — read pickup files the boot summary surfaces, when the user
  wants detail.

If a capability is unavailable in this runtime, say which one is missing
and continue with the deterministic local path where possible (e.g., read
MEMORY.md and the pickups directory directly if the CLI cannot be run).

## Judgment

- Boot is a summary, not an action plan. Surface state; let the user pick
  the thread.
- Open threads in pickups are write-time hypotheses. Before acting on one,
  re-verify it upstream (the live system, the actual file, the real
  ticket) — the world may have moved since the pickup was written.
- If the ledger warns about another active session, say so prominently:
  parallel sessions writing the same pickup or memory store can clobber
  each other. Suggest the user confirm the other session is really done.
- If MEMORY.md is near its size cap, mention it once — boot is the moment
  the user feels index bloat, because that file rides along every session.
- A topic argument means the user already knows what they want; lead with
  the recall results and compress the rest of the boot output.

## Adapter Notes

- This runtime loads MEMORY.md automatically; do not re-print its full
  contents — summarize tiers from MEMORY-INDEX.json instead.
- The SessionStart hook already emits a compact boot block. If that block
  is visible in context, do not duplicate it; expand on it.

<!-- Source: skills/tether/SKILL.md — edit the source and reinstall; installed copies are overwritten. -->
