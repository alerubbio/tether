#!/bin/sh
# Tether installer — idempotent. The repo is the source of truth; this
# copies core/, hooks/, jobs/ and the CLI into the state home, links the
# CLI onto PATH, creates the unified memory symlink, and renders skills
# into the runtime skills directory.
#
# GOTCHA: editing the repo does nothing until you re-run this (or run
# `tether update`). `tether doctor` reports repo-vs-installed drift.
#
# Env overrides:
#   TETHER_HOME       state home        (default ~/.tether)
#   TETHER_WORKSPACE  workspace parent   (default $HOME)
#   TETHER_RUNTIME    agent runtime config dir, holds skills + settings.json
#                     (default ${XDG_CONFIG_HOME:-$HOME/.config}/tether)

set -eu

REPO_DIR="$(cd "$(dirname "$0")" && pwd)"
STATE_HOME="${TETHER_HOME:-$HOME/.tether}"
WORKSPACE="${TETHER_WORKSPACE:-$HOME}"
RUNTIME_DIR="${TETHER_RUNTIME:-${XDG_CONFIG_HOME:-$HOME/.config}/tether}"

# --- python 3.11+ ----------------------------------------------------
PY=""
for cand in python3.13 python3.12 python3.11 python3; do
  if command -v "$cand" >/dev/null 2>&1; then
    if "$cand" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)'; then
      PY="$(command -v "$cand")"
      break
    fi
  fi
done
if [ -z "$PY" ]; then
  echo "install: Python 3.11+ is required and was not found on PATH" >&2
  exit 1
fi
echo "using $PY"

# --- state home scaffold ---------------------------------------------
mkdir -p \
  "$STATE_HOME/state/workspaces/default/rules" \
  "$STATE_HOME/notes/workspaces/default/pickups/_archive" \
  "$STATE_HOME/notes/workspaces/default/longform" \
  "$STATE_HOME/ledger" \
  "$STATE_HOME/bin"

# --- unified memory store symlink ------------------------------------
# The runtime keeps native auto-memory per workspace, slug derived from
# the workspace path (non-alphanumerics become dashes). That native dir
# is canonical; our memory path is a symlink to it. Never two copies.
SLUG="$(printf '%s' "$WORKSPACE" | sed 's/[^A-Za-z0-9]/-/g')"
NATIVE_MEMORY="$RUNTIME_DIR/projects/$SLUG/memory"
mkdir -p "$NATIVE_MEMORY"

MEMORY_LINK="$STATE_HOME/state/workspaces/default/memory"
if [ -L "$MEMORY_LINK" ]; then
  ln -sfn "$NATIVE_MEMORY" "$MEMORY_LINK"
elif [ -d "$MEMORY_LINK" ]; then
  if [ -z "$(ls -A "$MEMORY_LINK")" ]; then
    rmdir "$MEMORY_LINK"
    ln -s "$NATIVE_MEMORY" "$MEMORY_LINK"
  else
    echo "install: $MEMORY_LINK is a real, non-empty directory." >&2
    echo "  Reconcile its contents into $NATIVE_MEMORY, remove it, and" >&2
    echo "  re-run — two memory copies must never exist." >&2
    exit 1
  fi
else
  ln -s "$NATIVE_MEMORY" "$MEMORY_LINK"
fi
echo "memory -> $NATIVE_MEMORY"

# --- installed copy ---------------------------------------------------
for sub in core hooks jobs; do
  rm -rf "${STATE_HOME:?}/$sub"
  cp -R "$REPO_DIR/$sub" "$STATE_HOME/$sub"
done
find "$STATE_HOME" -name __pycache__ -type d -exec rm -rf {} + 2>/dev/null || true
cp "$REPO_DIR/bin/tether" "$STATE_HOME/bin/tether"
chmod +x "$STATE_HOME/bin/tether" "$STATE_HOME/hooks/"*.py

# --- CLI on PATH -------------------------------------------------------
mkdir -p "$HOME/.local/bin"
ln -sfn "$STATE_HOME/bin/tether" "$HOME/.local/bin/tether"
case ":$PATH:" in
  *":$HOME/.local/bin:"*) ;;
  *) echo "WARNING: ~/.local/bin is not on PATH — add it to your shell rc" >&2 ;;
esac

# --- render skills into the runtime ----------------------------------
"$PY" "$REPO_DIR/adapters/anthropic/render.py" \
  --skills-dir "$REPO_DIR/skills" \
  --target "$RUNTIME_DIR/skills"

# --- install manifest --------------------------------------------------
"$PY" - "$REPO_DIR" "$STATE_HOME" <<'PYEOF'
import hashlib, json, os, sys

repo, state_home = sys.argv[1], sys.argv[2]
sys.path.insert(0, repo)
from core import __version__


def tree_hashes(root, subdirs=("core", "hooks", "jobs"), files=("bin/tether",)):
    out = {}
    for sub in subdirs:
        base = os.path.join(root, sub)
        if not os.path.isdir(base):
            continue
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = [d for d in dirnames if d != "__pycache__"]
            for fn in sorted(filenames):
                if fn.endswith(".pyc"):
                    continue
                full = os.path.join(dirpath, fn)
                h = hashlib.sha256()
                with open(full, "rb") as fh:
                    h.update(fh.read())
                out[os.path.relpath(full, root)] = h.hexdigest()
    for rel in files:
        full = os.path.join(root, rel)
        if os.path.isfile(full):
            h = hashlib.sha256()
            with open(full, "rb") as fh:
                h.update(fh.read())
            out[rel] = h.hexdigest()
    return out


manifest = {
    "version": __version__,
    "repo": repo,
    "files": tree_hashes(repo),
}
with open(os.path.join(state_home, "install.json"), "w") as fh:
    json.dump(manifest, fh, indent=2)
    fh.write("\n")
print(f"manifest written (v{__version__})")
PYEOF

# --- hook wiring reminder ----------------------------------------------
SETTINGS="$RUNTIME_DIR/settings.json"
if [ -f "$SETTINGS" ] && grep -q "$STATE_HOME/hooks/session_start.py" "$SETTINGS" 2>/dev/null; then
  echo "runtime hooks: already wired"
else
  echo "runtime hooks: NOT wired. Review and apply with:"
  echo "  $PY $REPO_DIR/scripts/wire_hooks.py --diff"
  echo "  $PY $REPO_DIR/scripts/wire_hooks.py --apply"
fi

echo "install complete."
