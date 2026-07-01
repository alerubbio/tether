# Installing Tether

## Requirements

- Python 3.11+ (the CLI re-execs onto `python3.11`+ if the default
  `python3` is older)
- POSIX shell, `git`
- A `~/.local/bin` on PATH (the installer warns if it isn't)

## What `install.sh` does

1. Verifies a Python 3.11+ interpreter.
2. Scaffolds the state home:

   ```
   ~/.tether/
     state/workspaces/default/memory/    -> symlink (see below)
     state/workspaces/default/rules/
     notes/workspaces/default/pickups/
     notes/workspaces/default/pickups/_archive/
     notes/workspaces/default/longform/
     ledger/events.jsonl                 (created on first event)
     core/  hooks/  jobs/  bin/          installed copies
     install.json                        manifest (version + file hashes)
   ```

3. Creates the **unified memory symlink**: derives the runtime's
   per-workspace auto-memory directory from the workspace path (slug =
   path with non-alphanumerics dashed), creates it if absent, and links
   `state/workspaces/default/memory` to it. If a real, non-empty
   directory already sits at the link path, the installer stops and asks
   you to reconcile — two memory copies must never exist.
4. Copies `core/`, `hooks/`, `jobs/`, and the CLI into `~/.tether`, and
   symlinks `~/.local/bin/tether` to the installed CLI.
5. Renders skills through `adapters/anthropic/` into the runtime's
   skills directory.
6. Writes `install.json` so `tether doctor` can detect repo-vs-installed
   drift.

The installer is idempotent — re-running it is the standard way to pick
up repo changes (`tether update` does exactly that, with a `git pull`
first when a remote exists).

### Environment overrides

| Variable | Default | Meaning |
|---|---|---|
| `TETHER_HOME` | `~/.tether` | state home |
| `TETHER_WORKSPACE` | `$HOME` | workspace parent (drives the memory slug) |
| `TETHER_RUNTIME` | `${XDG_CONFIG_HOME:-~/.config}/tether` | agent runtime config dir (holds skills + `settings.json`); point it at your agent's config dir to wire session hooks |

## Hook wiring (separate, reviewed step)

Session hooks (boot context on SessionStart, ledger events on
Stop/SessionEnd) are wired into the runtime's `settings.json` by deep
merge. Because that file can carry load-bearing safety config, the
installer never touches it; instead:

```sh
python3 scripts/wire_hooks.py --diff    # review the exact change
python3 scripts/wire_hooks.py --apply   # timestamped backup, then write
```

The merge only appends to hook arrays; every existing key is preserved,
and re-running is a no-op once wired.

## Verifying

```sh
tether doctor    # symlink, indexes, ledger, PATH, repo-vs-installed drift
tether boot      # should print a (mostly empty) boot summary on day one
```

## Updating

```sh
tether update
```

Remember the drift gotcha: edits in the repo do nothing until this runs.
