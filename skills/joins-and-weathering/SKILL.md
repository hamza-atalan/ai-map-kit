---
name: joins-and-weathering
description: Softens every place where surfaces meet (wall-floor, corners, box-like edges, stairs, floor edges, thresholds, wall-rock) and ages them (moss, stains, dirt, wood, rust). Use when a scene shows straight clean lines, cut-looking edges, gaps between surfaces, flicker, repeated stains, camouflage-like moss, or new-looking wood or iron.
---

# Joins and weathering

One rule above all: **no hard, straight line where two surfaces meet, and nothing repeats.**

## Order
1. Do this after breaks (skill breaks-and-ruins) and after base light is approved (skill map-workflow).
2. Geometry first: gaps, open edges, double faces, box corners.
3. Then surface: wall foot, moss, stains, wood, rust.
4. Show before and after from the same camera, wait for the yes.
5. Run the checks (skill check-and-delivery).

## Which card when
| Situation | Card |
|---|---|
| straight clean line at the foot of a wall | references/wall-foot.md |
| connecting the wall foot shader, contact maps | references/wall-foot-use.md |
| damp zone too high, dark or regular | references/wall-foot-settings.md |
| corners and edges look like boxes, stairs look pieced | references/edges-and-stairs.md |
| floor or paving edge: slit, step, ends in a line, flicker, doorway | references/floor-edges.md |
| gap between wall and rock or tower | references/wall-to-rock.md |
| moss, grass tint | references/moss.md |
| stains, tally marks, stretched or smeared picture on round things | references/stains-and-tiling.md |
| wood looks combed, new or wrong colour | references/wood.md |
| iron looks new or evenly orange | references/iron-rust.md |
| room corner or doorway: how two walls join | references/walls-meeting.md |
| wiring the shader files into one lit material | references/stone-room.md |

Soil and rock sheets in the open (open edges, sawtooth borders): skill rock-and-terrain.

`shaders/`: wall_foot, stains, moss, rust, join_noise (URP includes); StoneRoom.shader + JoinMaps.cs (ready example).
`scripts/`: contact_maps.py, noise_map.py (numpy, scipy, opencv). No textures are included.

Status: looks tuned in the source project; the include files compiled unmodified in Unity 6000.6 in one exam room.
