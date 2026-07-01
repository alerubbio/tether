#!/usr/bin/env python3
"""CI secrets/path scan over the repo tree.

Fails (exit 1) on:
  * secret-shaped strings (key patterns from core.skills.SCRUB_PATTERNS)
  * machine-absolute user home paths (same pattern set)
  * committed env files (.env, .env.*)
"""

import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, REPO)

from core import skills  # noqa: E402


def main() -> int:
    failures = 0

    for finding in skills.scan_tree(REPO):
        print(f"scrub hit: {finding['file']} [{finding['pattern']}] "
              f"{finding['snippet']!r}")
        failures += 1

    for dirpath, dirnames, filenames in os.walk(REPO):
        dirnames[:] = [d for d in dirnames if d not in (".git", "__pycache__")]
        for fn in filenames:
            if fn == ".env" or fn.startswith(".env."):
                print(f"committed env file: "
                      f"{os.path.relpath(os.path.join(dirpath, fn), REPO)}")
                failures += 1

    if failures:
        print(f"\nci_scan: {failures} finding(s)")
        return 1
    print("ci_scan: clean")
    return 0


if __name__ == "__main__":
    sys.exit(main())
