# Placing props

**Problem** Props block the way, close pockets, float, sit inside a wall; invisible colliders stay; camp things inside the rampart; embers spill out of a bowl.
**Cause** Placed from the plan or from bounding boxes; old collider not updated.
**Fix**
- Along wall feet, corners, cells; nothing between two doors; on open floor only things under 17 cm without collider.
- Wall things on the real wall face, never by bounds or fixed radius.
- Camp: at least 0.5 m from wall or rock, camp centre at least 7 m from the rampart; contents inside the container's inner profile. No room: the program fails, do not force.
- After rebuilding a room compare prop and collider positions.
**Settings** Path widths from STATE.
**Script** none included for placing. `checks.content_outside` (skill rock-and-terrain).
**Check** Walk lines through every passage; nothing floats or is buried. A straight test line that passes through a wall is a false alarm.
**Tried and failed** Pushing everything to the edge (absurd); fixed radius.
**Status** tested only in the source project; upper tower floors were not walked.
