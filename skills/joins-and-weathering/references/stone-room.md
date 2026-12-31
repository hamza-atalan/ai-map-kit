
# Stone room shader
`shaders/StoneRoom.shader` (`Set/StoneRoom`) joins the include files of the folder into one lit URP shader.
`shaders/JoinMaps.cs`: put one in the scene; it hands pictures and room sizes to the shader.

**`_Mode`** 0 wall, 1 floor, 2 loose stone (triplanar), 3 wood, 4 ceiling, 5 clay, 6 iron. One material per use.

**Room sizes (JoinMaps)** `area` x, z of a square covering the room with margin, and its side; `room` walkable
floor xMin, zMin, xMax, zMax; `wallSpan` metres of all walls unrolled and wall height; `floorY`; `wornSize`.
Material: `_FloorTiles` stones per UV unit of the floor picture; `_MossUpTo` moss height on loose stones.

**Pictures**
| Field | Made by |
|---|---|
| joinNoise | scripts/noise_map.py |
| contactWall, contactCorner | scripts/contact_maps.py |
| stainWall, stainFloor, mossWall, mossFloor (grey masks) | you (tileable noise; no script here) |
| grit, gritNormal, worn (alpha = where it starts), wornNormal, rock, rust | you (from your own textures) |

The exam made the unscripted ones with its own generator; that part is not in the set.

**Status** ran in Unity 6000.6 batch mode on a copy of the exam scene (1 January 2027): compiled, pictures differ from
the exam's own shader by at most 1.2 of 255 on average. Ember surfaces are not in this shader (the trial left them on the old one).
With only these sizes (8 x 8 m room, 4 m high); other sizes not tried.
