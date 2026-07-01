---
name: skills-audit
description: Verify every installed skill has valid frontmatter, the full contract section set, a capability.json, and no secrets or absolute user paths.
---

## Neutral Contract

- **Command ID:** tether.skills-audit
- **Aliases:** audit-skills
- **Mode:** read
- **Requires:** fs.read, proc.exec
- **Side effects:** none (report only; fixes go to the repo source, not
  the installed copies)

## Triggers

- A new skill was added or an existing one edited.
- Before tagging a release of the repo.
- A skill behaves oddly at invocation time (bad frontmatter is the usual
  cause).

## Inputs

- None required. Optional: one skill name to audit in isolation.

## Stop Conditions

- Per-skill findings reported (clean skills get one line). Fixes are
  edits to `skills/<name>/` in the repo followed by a reinstall — never
  patch the installed copy, it's overwritten on every install.
- All clean: say so and stop.

## Logical Capabilities

- `fs.read` — read SKILL.md and capability.json for each skill folder.
- `proc.exec` — run the structure audit against the repo's skills dir.

If a capability is unavailable in this runtime, say which one is missing
and continue with the deterministic local path where possible (the
required-section list is fixed; checking is a read-and-compare).

## Judgment

- The contract sections exist so any runtime can adopt a skill without
  guessing: a missing Stop Conditions section is a real defect (the skill
  never says when to stop), not paperwork.
- Scrub hits are release blockers. A machine-absolute user path breaks
  the next machine; a token-shaped string in a skill is a leak even if
  it's expired. Replace paths with `~` forms and move secrets out of
  skills entirely.
- Frontmatter description length matters because runtimes use it for
  skill selection — a description under 40 chars is usually too vague to
  route on. Rewrite for "when would I pick this skill", not what it is.
- Judgment sections should contain distilled rules, not restated
  mechanics. If a Judgment section just paraphrases the CLI flags, flag
  it as hollow.

## Adapter Notes

- Audit the repo's `skills/` (source of truth). The installed copies
  under the runtime's skills directory are rendered artifacts; auditing
  them only tells you about the last install.

<!-- Source: skills/skills-audit/SKILL.md — edit the source and reinstall; installed copies are overwritten. -->
