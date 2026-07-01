#!/usr/bin/env python3
"""CI structure validation: every skill must have valid frontmatter, the
full contract section set in order, and a well-formed capability.json."""

import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, REPO)

from core import skills  # noqa: E402


def main() -> int:
    results = skills.audit_all(os.path.join(REPO, "skills"))
    if not results:
        print("validate_skills: no skills found")
        return 1
    failures = 0
    for name, issues in sorted(results.items()):
        if issues:
            failures += 1
            print(f"{name}: INVALID")
            for issue in issues:
                print(f"  - {issue}")
        else:
            print(f"{name}: ok")
    if failures:
        print(f"\nvalidate_skills: {failures} invalid skill(s)")
        return 1
    print("validate_skills: all skills valid")
    return 0


if __name__ == "__main__":
    sys.exit(main())
