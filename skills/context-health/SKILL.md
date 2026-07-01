---
name: context-health
description: End-to-end health check of the context infrastructure — symlink, index, ledger, pickups, and installed-copy currency.
---

## Neutral Contract

- **Command ID:** tether.context-health
- **Aliases:** health, doctor
- **Mode:** read
- **Requires:** fs.read, proc.exec
- **Side effects:** none (reports only; fixes are separate, approved steps)

## Triggers

- Something feels off: boot output missing, recall finding nothing it
  should, hooks not firing.
- After an install, update, or machine migration.
- Periodic check (monthly, or before relying on the system for a big
  push).

## Inputs

- None.

## Stop Conditions

- `tether doctor` output relayed with each failure mapped to its concrete
  fix command. Apply fixes only with approval, one at a time, re-running
  doctor after each.
- Doctor clean: say so in one line and stop.

## Logical Capabilities

- `proc.exec` — run `tether doctor`.
- `fs.read` — inspect whatever doctor flags.

If a capability is unavailable in this runtime, say which one is missing
and continue with the deterministic local path where possible (each
doctor check is a simple file/symlink/JSON inspection that can be done
manually).

## Judgment

- The memory symlink is the most load-bearing check: if
  `~/.tether/state/workspaces/default/memory` is a real directory instead
  of a symlink, two memory copies exist and are silently diverging. Treat
  that as the first thing to fix, and reconcile contents before
  re-linking.
- Repo-vs-installed drift is the classic gotcha: edits to the repo do
  nothing until reinstall. If doctor reports drift, the fix is `tether
  update` (or re-running install.sh), not editing the installed copy.
- A malformed ledger line means something wrote to it by hand — fix the
  line, but also find what wrote it; the ledger is append-only via the
  CLI/hooks.
- Orphaned pickups (active status, ancient last_updated) are a process
  smell, not a file problem: the fix is a real status decision (still
  active? shelve it? archive it?), made by the user.

## Adapter Notes

- Also verify this runtime's hooks are wired: the settings file should
  reference the session_start and session_end hook scripts under
  `~/.tether/hooks/`. Missing wiring explains an empty ledger.

<!-- Source: skills/context-health/SKILL.md — edit the source and reinstall; installed copies are overwritten. -->
