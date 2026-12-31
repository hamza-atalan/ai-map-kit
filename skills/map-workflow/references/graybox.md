# Grey blockout (stage 3)

**Problem** Changing the layout after texturing doubles the work. A big change was understood wrongly four times in one night.
**Cause** Wrong order. An old word ("the stairs") pointed at the wrong thing while the new one was in small print.
**Fix**
- First a grey, walkable, empty model. The user walks it. Stone, light and props come after.
- Breaks are only marked (place and size). They are cut after the textures are chosen.
- State a big change in one sentence and confirm the place on the user's own screenshot before building.
- Keep merged or walled-off parts reachable: check by walking, not by looking at the plan.

**Settings**
- Indoor: walls, floors, stairs, doors, ceiling heights.
- Outdoor: ground height, paths, keep-out places (camps, walls, bridges). Shape the ground before putting rock on it.

**Script** none here. Walk checks: skill check-and-delivery.
**Check** Every path, stair and bridge walked from start to end, both ways.
**Tried and failed**
- Cutting breaks before or without the final texture: the whole break work was redone.
**Status** tested only in the source project.
