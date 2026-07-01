---
name: feedback-show-diffs-before-writes
description: Always show a diff before writing to shared config files
metadata:
  type: feedback
related: [project_recipe_box_import.md]
last_verified: 2026-05-20
reinforced: 0
---

When a change touches a config file that other tools also read, show the
diff and wait for approval before writing.

**Why:** a silent rewrite of the home-lab reverse-proxy config once
dropped a route another service depended on.

**How to apply:** generate the merged file, print a unified diff against
the current version, and apply only after an explicit yes. Keep a
timestamped backup beside the original.
