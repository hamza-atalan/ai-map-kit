# Stone map

**Problem** Breaking along joints needs to know every stone.
**Cause** Thresholds typed by hand fit one picture only; joint colour, width and depth differ per texture.
**Fix** The script picks by itself: which signal shows the joint (dark, light, colour, hollow), joint width, working resolution and threshold (where the stone count changes least). The texture edges are connected.
**Wide joints** (painted texture, thick mortar): the line search takes the two sides of a wide joint as two joints.
When it warns, or has counted joint bands as stones, the script finds stones as areas instead (two classes of
brightness or colour, each stone grown to the middle of the joint). Accepted only if stones are compact, alike in
size and the joint is one network. If that fails: `--mask MASK.png` (white = stone, black = joint).
**Settings** only `--width` (real texture width; for centimetre figures). Optional height map, `--mask`, `--selftest`.
**Script** `scripts/stone_map.py`. About 1 minute per texture. numpy and opencv only.
**Check**
- Built in: distinctness = joint strength / blotch strength, limit 3.5 (textures with joints measured 4.2 to 6.6, without 1.7 to 2.8). Below it: warning, exit code 2.
- Also warns: thin long "stones" or stones lying inside the joint area (joint counted as stone), median stone
  under 4.5 cm. `--selftest` plants both faults and must report them caught.
- The check cannot see one wrongly drawn stone. Always look at the marked picture.
**Results** (errors found by eye)
| Texture | Stones | Errors |
|---|---|---|
| mossy rough stone | 97 | 5 |
| ashlar | 17 | 0 (line off by 1 to 2 cm in 3 places) |
| rubble stone | 129 | 16 |
| brick | 395 | 10 |
| hand-painted, wide joints (area method) | 48 | 0 seen |
**Limits**
- Small filler stones in rubble merge into a neighbour.
- Empty mortar pockets may count as stones.
- A texture with very faint joints or none: expect failure.
- Wide joints with irregular stones may fail the area method's compactness test: draw a mask.
**Tried and failed** Hand-set path, size and thresholds; one extra colour trick per surface.
**Status** tried on 5 textures; 4 were used for tuning (the painted one too, so it is no longer a test texture).
