
# Walls meeting: room corner and doorway
The break script gives only straight flat walls. These joins are built by hand or by your own script.

**Room corner**
- Pinwheel layout: every wall starts at one inner corner and runs past the next corner by the wall thickness
  (8 m room, 0.7 m walls: each wall 8.7 m). The outer corner closes, no wall is cut at an angle.
- Break the straight inner line with stones sunk into both faces, row by row (about 30 cm), long and short in
  turn, sticking out 6 to 22 mm.

**Doorway**
- Make the hole as part of the wall outline (arch as a polyline), then triangulate.
- Close the thickness: one quad per outline segment (reveal), and a back face on the far side.
- Hide the cut edge with separate blocks: jambs long and short in turn, about nine arch stones, a few cm proud.
- Give jambs colliders, then run the walk and hole checks (skill check-and-delivery).

**Tried** In the exam the corner stones still read as separate blocks in a row, like a strip. Not solved.
**Status** used once, in one test room; no script in the set.
