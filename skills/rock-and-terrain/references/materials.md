# Materials

No texture files ship with this skill (draw your own, or use `earth_bank.py`, `wood.py`).
| Material | Texture | Values |
|---|---|---|
| cliff (slab, beds, crag, outcrops) | own rock picture, triplanar 3 m | tint .40 .385 .385, moss .36, dirt .45 |
| bank sides | own soil picture, triplanar 2.6 m | ground soil layer tint x (1, .98, 1.07) |
| bank top | ground layers soil and moss by world position | weight = vertex alpha; top where normal.y + noise x .5 passes .86 to 1.02 |
| ready rocks as cliff | same pictures, own material | tone .5 (1 - .7 smoothstep(.25, .9, r)), dirt = b, shift .2 |
| laid earth | the terrain's own maps by world position | no colour of its own, so no edge |
| rotten wood | `wood.py` picture, u along the grain | tints x .87 |

Cliff vertex colour: r x 2 = tone (darker in cracks), g = dirt at foot, b = worn edge, a = texture shift.
Use your own palette; from other games take form ideas only.
**Note** Tints were tuned to one palette and textures that are not included: treat them as starting values.
**Status** tested only in the source project.
