#!/usr/bin/env python3
"""Render skills for the Anthropic agent-CLI runtime.

This runtime consumes skill folders containing SKILL.md with name/
description frontmatter — structurally identical to the neutral source —
so rendering is: validate the contract, then copy the folder verbatim
into the target directory.

Usage: render.py --skills-dir <repo skills/> --target <runtime skills dir>
"""

import argparse
import os
import shutil
import sys

_HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(_HERE)))

from core import skills as skills_mod  # noqa: E402


def render(skills_dir: str, target: str) -> int:
    failures = 0
    rendered = 0
    for skill_dir in skills_mod.discover_skills(skills_dir):
        name = os.path.basename(skill_dir)
        issues = skills_mod.audit_skill(skill_dir)
        if issues:
            print(f"SKIP {name}: contract invalid", file=sys.stderr)
            for issue in issues:
                print(f"  - {issue}", file=sys.stderr)
            failures += 1
            continue
        dest = os.path.join(target, name)
        if os.path.isdir(dest):
            shutil.rmtree(dest)
        shutil.copytree(skill_dir, dest)
        rendered += 1
        print(f"rendered {name} -> {dest}")
    print(f"{rendered} skill(s) rendered, {failures} skipped")
    return 1 if failures else 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skills-dir", required=True)
    ap.add_argument("--target", required=True)
    args = ap.parse_args()
    os.makedirs(args.target, exist_ok=True)
    return render(args.skills_dir, args.target)


if __name__ == "__main__":
    sys.exit(main())
