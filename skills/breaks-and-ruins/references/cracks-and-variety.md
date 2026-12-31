# Cracks and variety

**Problem** Every break looks alike; rows and bands appear. A crack line hangs in mid-air.
**Cause** One cutter repeated. A wall was removed but the strip drawn on it stayed.
**Fix**
- Mix: thin joint cracks and branching cracks often, a crack with fallen stones sometimes, a wide split rarely. No two alike.
- Two walls of a corner must read as the same stone.
- Delete crack strip triangles that have no surface within 3 cm behind them.
- A hidden entrance is a real upright fissure: at least 40 percent higher and wider than the first draft, cracks running through the whole passage, floor broken too.
**Settings** `--seed` and `--break-width` give each break its own shape.
**Script** breaks: `break_wall.py`. Cracks and fissures: none included (made by project editor tools).
**Check** Automatic repeat check: none, use eyes. Hanging strips: search for surface behind each strip triangle (not included).
**Tried and failed** unknown.
**Status** weak for cracks and fissures; tested only in the source project.
