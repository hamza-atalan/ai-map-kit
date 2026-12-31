# Wall foot numbers

Values are those of the source (enclosed). **Open area: not measured (unknown);** start with the same and judge by eye.

| Number | Changes | Start |
|---|---|---|
| footScale | height of the damp zone; bigger = lower | 1 wall (ends about 1.25 m); 2.2 low wall (about 0.55 m) |
| floorY | where the foot is | floor height |
| wornAmount | strength of crumbled stone | 1; 0 = no picture |
| wornTint | its colour | wall multiplier x large tone (stains.hlsl) |
| 0.66, 0.61, 0.59 | how dark the damp is per channel | as is |
| 0.05 .. 1.25 (damp) | where damp is full / gone, m | as is |
| 0.90, 0.045, 0.22 (salt) | height, width, strength of the pale line | as is |
| 0.10, 0.09, 0.075 | colour of that line | as is |
| 0.07 and 0.75 (soil) | soil height above the floor, strength | as is |
| 0.044, 0.032, 0.020 | soil colour | as is |
| 0.42 and 0.10 m | darkening right in the seam | as is |
| 41, 9, 12, 3.1 m | sizes of the irregularity | as is |
| JOIN_CELL 2, shift 0.70 | walls this far apart differ in pattern | your wall grid |
| JOIN_WALL_RADIUS 1.6 | reach of floor grit | same in contact_maps.py |
| JOIN_CORNER_RADIUS 1.4 | reach of corner damp | same in contact_maps.py |
| 0.55, 0.53, 0.47 | grit tint | as is |
| 0.10 .. 0.42, 0.95 (floor) | grit band and its strength | as is |
| 0.70 x corner | more grit in corners | as is |
| 0.55, 0.30 (floor) | floor darkening at the wall, wider | as is |

Colours are linear.

**Status** looks tuned only in the source project; the include files compiled unmodified in Unity 6000.6 in one exam room.
