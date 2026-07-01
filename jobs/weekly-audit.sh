#!/bin/sh
# Optional maintenance job: run the full audit and the doctor check.
# Schedule it weekly (launchd, cron, or a runtime scheduler) — output is
# plain text, suitable for a log file or a notification body.

set -eu
TETHER="${TETHER_BIN:-$HOME/.local/bin/tether}"

echo "=== tether weekly audit: $(date -u +%Y-%m-%dT%H:%M:%SZ) ==="
"$TETHER" audit || true
echo
"$TETHER" doctor || true
