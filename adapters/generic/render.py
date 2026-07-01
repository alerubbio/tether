#!/usr/bin/env python3
"""Render skills into runtime-neutral form.

Output is one folder per skill containing SKILL.md with the
runtime-specific `## Adapter Notes` section removed, plus capability.json
verbatim — suitable for any runtime that can read markdown contracts.

Usage: render.py --skills-dir <repo skills/> --target <output dir>
"""

import argparse
import os
import re
import shutil
import sys

_HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(_HERE)))

from core import skills as skills_mod  # noqa: E402

ADAPTER_SECTION_RE = re.compile(
    r"^## Adapter Notes\n.*?(?=^## |^<!--|\Z)", re.MULTILINE | re.DOTALL
)


def render(skills_dir: str, target: str) -> int:
    rendered = 0
    for skill_dir in skills_mod.discover_skills(skills_dir):
        name = os.path.basename(skill_dir)
        dest = os.path.join(target, name)
        if os.path.isdir(dest):
            shutil.rmtree(dest)
        shutil.copytree(skill_dir, dest)

        skill_md = os.path.join(dest, "SKILL.md")
        with open(skill_md, encoding="utf-8") as fh:
            text = fh.read()
        with open(skill_md, "w", encoding="utf-8") as fh:
            fh.write(ADAPTER_SECTION_RE.sub("", text))
        rendered += 1
        print(f"rendered {name} -> {dest}")
    print(f"{rendered} skill(s) rendered (generic)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skills-dir", required=True)
    ap.add_argument("--target", required=True)
    args = ap.parse_args()
    os.makedirs(args.target, exist_ok=True)
    return render(args.skills_dir, args.target)


if __name__ == "__main__":
    sys.exit(main())
