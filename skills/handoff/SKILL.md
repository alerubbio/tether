---
name: handoff
description: Persist in-flight state at session close — update the active pickup in full prose and append a handoff event to the ledger.
---

## Neutral Contract

- **Command ID:** tether.handoff
- **Aliases:** close, wrap-up
- **Mode:** write
- **Requires:** fs.read, fs.write, proc.exec
- **Side effects:** edits one pickup file; appends one ledger event

## Triggers

- The user signals the session is ending ("wrap up", "that's it for
  today", "hand off").
- A project reached a natural pause with threads still open.
- A project just completed (handoff then archives the pickup).

## Inputs

- Which project this session touched (infer from the conversation; ask
  only if genuinely ambiguous).
- What shipped, what's still open, and the concrete next step.

## Stop Conditions

- Pickup updated, `tether handoff` run (ledger event appended), and a
  one-line confirmation given. Nothing else — handoff is not the moment
  to start new work.
- If no meaningful work happened this session, append nothing and say so;
  an empty handoff is noise in the coverage stats.

## Logical Capabilities

- `fs.write` — update or create the pickup file under
  `~/.tether/notes/workspaces/default/pickups/`.
- `proc.exec` — run `tether handoff --project <slug> --pickup <path>`.

If a capability is unavailable in this runtime, say which one is missing
and continue with the deterministic local path where possible (e.g., if
the CLI cannot run, append the ledger JSONL line directly per the format
in the pickup/ledger docs).

## Judgment

- Write the pickup for a cold reader: full prose, no session shorthand.
  The test is "could someone with zero context pick this up Monday?"
- Pair every external ID with a human-readable label ("importer job
  'parse-v2'", not just "parse-v2").
- Open threads are hypotheses at write time — phrase them as observations
  to re-verify, not as facts ("rounding looked off in spot checks; verify
  against the conversion table before changing code").
- Skip anything the runtime's auto-memory already captured this session —
  the pickup carries project state, not duplicate facts. Durable facts
  belong in memory files, not pickups.
- Status discipline: Active means someone should pick it up; Shelved means
  deliberately parked (say why); Complete means move it to `_archive/`.
- Bump `last_updated` to today. A pickup with a stale stamp reads as
  abandoned even when it isn't.

## Adapter Notes

- This runtime fires a session_end ledger event from its Stop/SessionEnd
  hooks automatically; the handoff skill only adds the handoff event.
- Durable facts learned this session should already be in auto-memory; if
  one clearly is not, write it as a memory file, not into the pickup.

<!-- Source: skills/handoff/SKILL.md — edit the source and reinstall; installed copies are overwritten. -->
