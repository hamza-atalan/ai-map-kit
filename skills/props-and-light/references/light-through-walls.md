# Light through walls

**Problem** A lamp lights the stone of the room behind the wall.
**Cause** Lamps cast no shadows.
**Fix** A precomputed distance map per lamp, used by the shader; rebake after any door, wall or lamp change.
**Settings**
- Enclosed: needed.
- Open: only near walls and towers.
**Script** `shaders/lamp_shadow.hlsl`, `scripts/LampShadowData.cs` (runtime), `scripts/LampDistanceBake.cs` (Editor).
Use: add LampShadowData to a root; call `LampDistanceBake.Bake(lamps, stoneMeshFilters, "Assets/.../LampAtlas.asset",
"Assets/.../LampIds.asset", data)`; in the light loop `light.color *= Light_LampReach(lampPos, positionWS, geometricNormal)`.
lampPos: read it from URP's light data with the same index `GetAdditionalLight` uses (see RealtimeLights.hlsl).
**Numbers** (used in a castle under open sky)
- 128 rays per side + 3 border, 12 lamps per atlas row: sharper shadow vs atlas size. Cell 1 m: two lamps in one stop the bake.
- ray length = range + 1 m. Max 250 lamps. Temporary layer 31 must be free.
- 0.05 + 0.022 x distance: lift off the surface; 0.05 + 0.012 x distance: bias. Raise both if shadow speckles.
**Not taken** The light loop is a copy of URP's own UniversalFragmentPBR (Unity's code): copy it from your URP
package and add the line above. Also left out: a sky map that dims outdoor ambient indoors (other system, fixed places).
**Check** No light on the far side of walls; lamps inside stone. Closed doors must be given to the baker, or the map goes stale.
**Tried and failed** Long range or boost instead of position.
**Status** tested only in the source project; the generic version has not been compiled in Unity.
116 lamps in one part of the source.
