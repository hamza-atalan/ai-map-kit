# Judging light

**Problem** Decisions made under a forgotten inspection sun; white glare; one wall of a corner brighter; night preview left the scene changed; indoor stays bright under the sun.
**Cause** Temporary objects saved; broken normals (NaN) on tiny faces; an extra light; render settings not restored.
**Fix**
- Before any visual verdict: zero temporary lights and objects.
- Glare: repair normals and guard the shader.
- Two walls differ: look for an extra light first, never a material value.
- Change render settings only with try/finally; wait one editor frame after ambient changes; only copies of sky materials.
- One scene with a sun: lower ambient and fog by camera position in Play.
**Settings** Enclosed: own flat ambient and fog. Open: main game's sun.
**Script** none included.
**Check** No temporary light; no NaN normal; `git status` clean after a preview; four wall directions measured.
**Tried and failed** Judging from the raw picture or an editor lamp; silent compensation in materials.
**Status** tested only in the source project; the interior darkening stayed partly unsolved (bottom of a shaft stayed pale).
