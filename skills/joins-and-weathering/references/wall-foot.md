# Wall foot

**Problem** Wall and floor meet in a clean straight line. A painted foot shows as a line in mid-air in a stairwell.
**Cause** Two flat surfaces meet. The dirt map also painted a foot where there is no floor.
**Fix**
- Damp, dark, uneven band plus small crumbled stones, on walls, piers, parapets and stair walls alike.
- Crumbs: no collider, no shadow, at most 2 cm above the floor.
- Paint a foot only where a floor exists. The shader can mirror the wall below instead.
**Settings**
- Enclosed: damp and soot.
- Open: earth, a few stones and moss at the foot.
**Script** `shaders/wall_foot.hlsl`. How to use it: references/wall-foot-use.md. Numbers: references/wall-foot-settings.md.
**Check** Every wall segment has a foot (list the missing ones). Look at 2 to 4 m.
**Tried and failed** A plain transition.
**Status** looks tuned only in the source project; the include files compiled unmodified in Unity 6000.6 in one exam room.
Some brazier piers in the source stayed without a foot.
