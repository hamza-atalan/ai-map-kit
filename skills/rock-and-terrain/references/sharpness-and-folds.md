# Sharpness and folded triangles

**Problem** Rocks look oval and melted, or sawn off. Black darts and slits on the rock.
**Cause** A limit on one side only rewards the opposite fault. Flattening and simplifying fold triangles.
**Fix**
- Flat broken faces with worn edges, one dial `sharp` 0 to 1 in `build.NEW`; the approved value was 0.2. Only the user changes it. It changes faces only, not place, size or path.
- Limit both ends.
- **After every step that moves or merges vertices: `facet.mend`** (soft shape, sharp shape and between).
- Simplify the whole surface first, then cut tiles with the same border normals.
**Settings** none.
**Script** `scripts/facet.py`, `shape.py`.
**Check** `cut_edges` at most 45 m per 100 m2, `flat` at least 44 percent, `folds` and `slits` 0 at sharpness 0, .2, .6, 1 and every detail step.
**Tried and failed** Noise planes in the field; moving vertices to single planes (tears, comb marks); shaving the worn mesh; simplifying tile by tile.
**Status** tested only in the source project.
