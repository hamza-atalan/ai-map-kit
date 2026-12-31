# Floor breaks

**Problem** A broken floor shows soil, or a wall tear stops dead at the floor.
**Cause** No layer under the floor; wall and floor broken separately.
**Fix** (rules for whoever builds it)
- Under a broken floor lies broken stone again, never earth.
- A torn wall tears the floor beside it too.
- The bottom of a hole is not a walkable floor: it gets no paving and is not counted as floor.
- An upward face nobody walks on gets no paving (it reads as a white slab or bright blade).
- A stone leaves whole or stays whole.
- A little rubble in front of every break, taking little space.
**Settings**
- Enclosed: every upward face at floor height uses the floor material, thresholds included.
**Script** none. `break_wall.py` handles flat walls only. Laying the wall method flat was planned and not done.
**Check** none. By eye at 1.7 m.
**Tried and failed** Soil under the broken floor (rejected).
**Status** weak: rules from the source project only, no usable script.
