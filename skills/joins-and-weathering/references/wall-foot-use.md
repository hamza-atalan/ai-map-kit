# Using the wall foot shader

**Simplest (no contact maps, no pictures of stone)**
1. Make the noise: `python scripts/noise_map.py Noise.png`; set it as `_JoinNoise`.
2. In a wall shader (not on floors or ledges), after the albedo:
   `float damp; Join_WallFootSimple(positionWS, geometricNormal, floorY, q, colour, damp);`
   q = positionWS.xy for faces looking along z, positionWS.zy for faces looking along x.
- Gives: ragged damp band, pale line, soil at the foot. No corners, no crumbled stone, no floor grit.
- Floor height is one number per material. Stairs or several floors in one mesh: compute the height yourself
  and call `Join_WallFoot` with it as z.

**Full (contact maps)**
1. Write the floor plan as rectangles, run `python scripts/contact_maps.py plan.json --out FOLDER` (format in the file).
2. Walls: `Join_ContactAt` on the corner map at p.xz + n.xz * 0.12, then `Join_WallFoot`.
3. Floors: both maps at p.xz, then `Join_FloorContact`. There is no floor grit without the maps.
4. Channel = `float4(1,0,0,0)` for level 1, and so on; rect = the same three numbers as in plan.json.

**The maps** RGBA = level 1-4. Wall: 1 at a wall or outside the floor, fading to 0 at 1.6 m. Corner: 1 in an inner
corner, 0 at 1.4 m. 2048 px, linear, clamp.

**Pictures you must supply (none included)**
| Picture | Kind | Tile |
|---|---|---|
| worn wall | crumbled, broken stone of the same rock; alpha = where crumbling starts first | 8 x 4 m |
| its normal | tangent normal | same |
| grit | small rubble and grains seen from above | 2 x 2 m |
| its normal | tangent normal | same |

Repeat, trilinear, anisotropic 4. Blend the normals with the returned weight.
Not taken: the source's stair-hall floor height (tied to its stair coordinates). Idea: from the position in the
stair hall compute the height of the flight under the pixel, pass `p.y - that` as z; return z = 9 where no floor is
at the foot (side over a shaft), so no foot is painted in mid-air.

**Status** looks tuned only in the source project; the include files compiled unmodified in Unity 6000.6 in one exam room.
