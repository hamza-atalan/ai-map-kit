# Surface faults

**Problem** Sky through walls, missing faces, inside-out wood, pieces in the air.
**Cause** Missing triangle, one-sided shell, negative volume, body touching nothing.
**Fix and check**
- Holes: compare surface area with the expected one AND shoot rays at eye height. A filling behind a wall hid missing faces from rays.
- Back face seen first = hole. Adding a twin triangle where seen is a patch; it hides design faults, so report it each time.
- Floating: measure real surface distance with a small threshold, inside merged tiles too, only against drawn ground.
- Solid meshes: signed volume positive; the preview must cull back faces like the engine.
- NaN normals cause white glare: check and repair.
**Settings** none.
**Script** `scan.backs`, `scan.hangs`, `scan.buried`.
**Tried and failed** 8.5 cm tolerance with box overlap for floating: said 0, there were 9. Smallest ray value alone goes negative next to a neighbour.
**Status** weak for floating parts: the source checks still missed some.
