# Proving checks

**Problem** A check says "passed" and catches nothing; a fixed fault returns; an unplanned change goes unnoticed.
**Cause** Untested checks; only new checks run; only counts compared.
**Fix**
- Plant each fault, require the proof to name it. A check already failing for another reason proves nothing.
- Keep a sound sample that must stay silent.
- First list what changed; a change the package did not plan is a fault, even if the scan is clean.
- Random rays move counts between runs: compare places, not numbers. A new scanner version rescans the old state too.
- State which parts a measure ran on.
- A closed-body test skips open bodies; when a body closes, compare the new overlap with the old file.
- Keep-out and skipped areas are written into the report.
**Settings** none.
**Script** `scripts/test_scan.py`; break checks: skill breaks-and-ruins.
**Check** Itself.
**Tried and failed** Counting a catch from an already failing check; comparing old and new scanner numbers.
**Status** tested only in the source project.
