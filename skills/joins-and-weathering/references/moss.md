# Moss

**Problem** A mossy wall foot beside a clean floor. Moss or grass looks like camouflage specks.
**Cause** Surfaces painted separately. Sharp fine noise used as a mask.
**Fix**
- Moss continues from the wall onto the floor beside it.
- Patchy, where water runs, from maps that do not tile; never a band.
- Read mask noise blurred (mip 5) with two close greens. This holds for every material.
**Settings** (source values, enclosed)
- amount (how much): wall 1, parapet 0.6, loose stones 0.55, paving 0.5 to 0.6.
- lightEnd (light green): (0.10, 0.15, 0.03); on paving (0.075, 0.112, 0.026) or (0.060, 0.092, 0.022). Dark end fixed.
- joint range (grey that counts as joint, full/none): (0.022, 0.045). box: rectangle with joint moss.
- gloss inside patches: 0 dry, 0.45 damp paving (`lerp(smoothness, 0.45, moss)`). Wet floor: dry 0.25, wet 0.94.
- area: 1, or 0..1 to keep moss and wetness to one part of the map.
- Open: more, at feet and on upward faces (`Join_MossUp` needs no map). Outdoor numbers: unknown.
**Script** `shaders/moss.hlsl` (needs `_JoinNoise`, scripts/noise_map.py).
**Maps you supply** (none included): where water runs, painted or generated once over the whole plan, not tiled
(wall picture and floor picture, grey); optionally a joint mask of the stone or joint marks in its alpha.
Projection for them: `Join_WallUv`, `Join_FloorUv` in shaders/stains.hlsl.
**Check** By eye at 3 to 4 m; look for bands and repeats.
**Tried and failed** Fine sharp noise.
**Status** looks tuned only in the source project; the include files compiled unmodified in Unity 6000.6 in one exam room.
