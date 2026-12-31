# Where soil, rock and masonry meet

**Problem** Soil ends in an open edge or flat shelf; rock borders zigzag; plain vertical rock.
**Cause** A sheet copies terrain triangles or is cut on a grid; the cover was left half done.
**Fix**
- Never copy terrain triangles or cut a sheet along a grid. Soften the slope first (blur about 1 m, shift 1.5 m of noise), lower the terrain under it, then grow rock.
- Soil is one surface from the masonry top to the terrain: on the wall's back edge, sloping at breaches, diving under the ground at its rim.
- Steeper than about 60 degrees: bulges (2.6 m and 1 m) and worn ledges (about 2.3 m), less beside a path.
- Walls: corners filled, foundation to the real ground.
- No rock in front of a door, in a room or on paving.
- Very steep faces: do not lay ground material flat from above; it stretches.
**Settings** Open air.
**Script** `scripts/build.py`; the measuring code of these checks is not included.
**Check** OPEN EDGE (more than 10 cm, rock 20 cm, of air under a visible border), SAW TEETH, PLAIN DROP, FOREIGN BODY: all 0.
**Tried and failed** Lowering sharpness to hide zigzag (only hides it). Slope material on a steep soil face (patchy).
**Status** weak: in the source project 307 open edges, 14 saw teeth and 7 plain drops were still failing at one stage.
