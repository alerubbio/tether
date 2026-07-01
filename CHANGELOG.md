# Changelog

## v0.1.0

Initial public release.

- Core package (stdlib-only, Python 3.11+): memory load/parse/grep,
  recall ranking (relevance × freshness × reinforcement + one-hop link
  traversal), related-link graph with broken/one-way detection,
  MEMORY.md + MEMORY-INDEX.json generation/validation with size-cap
  discipline, staleness candidates, pickup lifecycle, append-only
  session ledger with active-session and handoff-coverage queries,
  skill registry with structure audit and scrub scan.
- CLI: `boot`, `recall`, `handoff`, `audit`, `index`, `doctor`,
  `update` (installed-copy model with drift detection).
- Seven neutral-contract skills + anthropic/generic adapters.
- Idempotent installer with unified memory symlink; diff-first settings
  hook wiring with timestamped backups.
- Session hooks: boot context on SessionStart, ledger events on
  Stop/SessionEnd.
- Tests (27), CI (tests, secrets scan, structure validation), synthetic
  memory examples.
