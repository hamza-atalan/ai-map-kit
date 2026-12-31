# Earth and small stones

**Problem** A soil bump round every small stone, soil in every gap; small stones hang in the air.
**Cause** A heap per stone; the ground assumed smooth.
**Fix**
| Rock | Earth at its foot |
|---|---|
| under 1.5 m | none; sunk 20 to 35 percent |
| 1.5 to 3.5 m | none by default; if wanted only uphill, thin, at most a third of the ring |
| over 3.5 m, cliff foot | in corners and at the foot, at most 0.6 m, to zero at 22 degrees or less |
| no rock | none |
- Height function = the engine's triangles (Unity: two per 2 m cell, split from (0,0) to (1,1)).
- After a surface is removed, recheck what lay on it.
**Settings** Open air.
**Script** `build.earth_sheet`; `checks.floating` on every detail step.
**Check** `earth_on_small`, `lone_earth` 0; `earth_rim` at most 25 deg; `floating` 0.
**Tried and failed** Heaps per stone; filling gaps with soil; a smooth ground (stones 4 to 13 cm in the air).
**Status** tested only in the source project.
