# Joint breaking

**Problem** Breaks read as fake: nested rings or shapes that ignore the stones in the picture; half stones and slivers.
**Cause** The hole was drawn without knowing where the stones are.
**Fix** Scan the stones of the texture (stone map), then remove whole stones along their joints. A stone leaves whole or stays whole.
**What the script does**
1. Tiles the map over the wall; each stone copy gets its own number.
2. Measures the stone size; all depths, bevels and roughness are multiples of it (no fixed centimetres).
3. Big stones inside the torn area fall; filler stones and mortar pockets never start a break; a stone left unsupported falls too.
4. Some neighbours lose their face (crossing flat fracture planes) or shift as flat slabs; thin stone tails are rounded first.
5. A second stone course stands behind (see second-course).
6. Side and broken faces get a joint-free stone picture (`NAME_inner.png`) at real size, as a second material, 15%
   darker (`KOYU`). A broken-off face gets it pulled to its own stone's colour and brightness (extra atlas rows).
7. The second course stands back at least one stone size, at most 36 cm if stones are bigger (`EN_AZ_DERIN`).
**Settings**
- Enclosed or open: same script. Texture and wall size are the only inputs.
- The wall material must be placed by real position and scale, or the break does not match the picture.
- `stone_inner` uses the same shader and tint as the wall; do not brighten it.
**Show the depth** (in the engine, not done by the script)
- Light must graze the break from the side (a lamp beside it), not hit it head on or miss it: without the side
  shadow a break reads as a shallow niche.
- Put rubble (fallen stones) on the floor in front of it (skill props-and-light, `rubble.py`).
**Script** `scripts/break_wall.py` (needs the stone map). Output: `.obj .mtl .npz .json _inner.png`; UVs are in the model, no special shader.
**Check** `scripts/check_break.py`, then eyes: close, side, front.
**Tried and failed** See early-faults.
**Open points**
- Rubble stone: a small tooth at the top and box-like side stones can appear.
- Mortar-pocket crumbs on the lowest step with the mossy rough stone.
- Brick walls get heavy (about 46 thousand triangles for one break).
- Faces turned up toward a lamp still read light; that is light, not the picture.
**Status** tried on 5 textures; used in Unity once, before the face and depth changes.
