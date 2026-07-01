---
name: project-recipe-box-import
description: Recipe-box app importer normalizes units before tagging, not after
metadata:
  type: project
related: [feedback_show_diffs_before_writes.md]
last_verified: 2026-06-05
reinforced: 0
---

In the recipe-box app, the import pipeline must normalize units *before*
the tagging pass — the tagger keys on canonical unit names, and running
it first produced duplicate tags like "tbsp" vs "tablespoon".

**Why:** ordering constraint discovered after a bad import run; not
derivable from the code without reading both jobs.

**How to apply:** any new import stage slots in after normalization.
See also [[feedback-show-diffs-before-writes]] for how config changes to
the pipeline get reviewed. (Source: import run log, 2026-06-05.)
