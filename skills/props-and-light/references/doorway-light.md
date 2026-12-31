# Light at doorways

**Problem** A hard coloured line at the jamb; light of the next room cut off.
**Cause** One light layer per room plus extra spill lights.
**Fix** Light belongs to a place: the shader reads the light zone from the pixel position and lets the next room shine through the doorway with a soft edge. Lamps also keep the default layer, or players and mobs get no lamp light.
**Settings** Enclosed rooms with zones. Daylight enters only through real openings and fades softly.
**Script** `shaders/door_light.hlsl`. In your copy of URP's light loop (not included, it is Unity's code):
`DoorZone z = Light_GetZone(positionWS, normal, GetMeshRenderingLayer());` then per lamp
`float reach = Light_DoorWeight(z, light.layerMask, lampPos - _MapOrigin.xyz, positionWS - _MapOrigin.xyz);`
`light.color *= reach;` with `_DoorLight` < 0.5 use the normal layer test instead.
**Data you make** (no generator included)
- Zone map: 1 m cells, one block per level side by side, bottom row = smallest z. R = room layer bits + 32 x hall
  number (1-7, a stair shaft over two floors); G, B, A = up to 3 door numbers (from 1, 0 = none).
- Door table: one row per door, 3 texels. a = (0 wall plane in x / 1 in z, first face, second face);
  b = (side min, side max, y min, y max); c = (room bits on the negative side, on the positive side).
**Numbers** globals; source values: `_ZoneGrid` (0, -56, 160, 216), `_ZoneLevels` (0, 16, 4, 11.95),
`_RoomLayerBits` 30 (set with SetGlobalInteger). Lamp also keeps layer bit 0.
- 1.1 x t + 0.012: half width of the soft edge, wider behind the door. 0.15 m: sample the air before the face.
**Not taken** the fade between two open galleries (fixed shaft coordinates). Idea: on a slab edge blend the upper
and lower floor's lamps by height.
**Check** Look at every doorway from both sides (30 places in the source).
**Tried and failed** Hard rendering layer per room plus 55 spill lights: coloured line at every door.
**Status** tested only in the source project; the generic version has not been compiled in Unity.
Depends on room data.
