# Rubble

**Problem** Rubble looks like foam or boxes.
**Cause** A box wrapped in a wall picture.
**Fix**
- One mesh = one stone: worn edges, smooth normals, rock picture without masonry joints (triplanar).
- Broken building stone on a bed of grit; drop with physics or place so the lowest point is less than 3 cm above floor, grit or another stone.
- Never lighter or greyer than the wall behind it.
- None in a doorway lane or on the walk path.
**Settings**
- Enclosed: a little in front of each break, at wall feet.
- Open: the same stones; no heaps of earth around small ones (skill rock-and-terrain).
**Script** none included.
**Check** Nothing hangs (skill check-and-delivery). In the source project about 30 stones per floor were found hanging.
**Script** `python scripts/rubble.py ROOM.json OUT` (numpy, scipy, opencv): piles in front of breaks and crumbs
along the wall foot, as OBJ and npz (`rubble_` bigger than 17 cm: give a collider; `crumb_`: none, no shadow).
Room sizes, piles, walls and doorway gaps: `scripts/rubble.example.json`. Known: stones look round and alike.
OBJ is written for Unity's import (x mirrored); not tried in Unity.

**Tried and failed** Box rubble with wall picture.
**Status** tested only in the source project.
