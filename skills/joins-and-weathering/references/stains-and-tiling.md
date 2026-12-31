# Stains and tiling

**Problem** Small round stains, visible repeats, stretched picture on large or round structures, marks across joints.
**Cause** A tiling stain picture; wrong projection.
**Fix**
- Project stone pictures in world space. Use circular projection only when the face normal follows the circle.
- Blend stains; no small round spots.
- Scratched marks sit inside one stone, never across a joint; mix clear and nearly faded; decal 4 mm in front.
**Settings** (source values, enclosed; outdoor unknown)
- strength (contrast of stains): wall 1.7, ceiling 1.3, floor 1.2, everything else 0. Map value 0.72 = neutral;
  result never below 0.15.
- large tone (`Join_Macro`, 22.857 m): 0.62 dark to 1.12 light. Not on models with their own picture.
- wall map 320 x 112 m, floor map 164 m in the source; bottomY = lower edge of the wall picture.
**Script** `shaders/stains.hlsl`. The stain pictures are not included: grey, not tiled, soft blotches, linear,
one for all walls and one per floor level.
Not taken: the source's cleanup above stair landings and boss-room mirroring (fixed coordinates). Idea: where a
map painted a wall foot and no floor exists, read the mirrored part of the wall below.
**Check** Stretch search on UV-mapped parts (`scan.picture`; world-projected materials give false alarms, leave them out). Joint crossing of marks: no automatic check.
**Tried and failed** Circular projection on faces next to a tower.
**Note** World projection means the map cannot later be moved or rotated without the look shifting. If it must move, project in local space from the start.
**Status** looks tuned only in the source project; the include files compiled unmodified in Unity 6000.6 in one exam room.
