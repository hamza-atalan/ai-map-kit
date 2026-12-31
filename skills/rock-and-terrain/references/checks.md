# Checks

The worst 80 m block counts, not the average.
| Check | Limit | Fault behind it |
|---|---|---|
| cut_edges, flat | 45 m/100 m2, 44 % | sawn off / melted rocks |
| folds, slits | 0 | black darts and slits |
| overhang, tunnels | 1 %, 0 | horns, holes through rock |
| busy, lumps | 22 %, 56 % | tiring cliff (lumps is weak: look) |
| spires, upright, stumps | 0 | standing stones, pillars |
| beads, line | 5, 7 m | stone string or wall beside a path |
| bare, bare_everywhere | 2.5 m2, 0 | naked slope; keep-out hid a 15 m cliff |
| floating, inside_out, see_through | 0, 0, 2 % | pieces in the air, boards inside out |
| comb_marks, content_outside | 0 | comb-like wood, embers outside a bowl |

Card-level (code not included): SEEN 0.05 %, WALKED no step over 30 cm, RIGHT SIDE OUT 0.05 %, OPEN EDGE, SAW TEETH, PLAIN DROP, FOREIGN BODY 0.

**Lessons**
- Run old and new checks every time, at every setting the user can choose, against the last accepted version with the same meter.
- A preview must draw the same height file with the engine's triangles.
- Feed the measured place back into the next round; rerolling the whole map does not converge.
- Rock stands at least 12 cm over the soil inside its border.
- Two rules that fight (cover every slope / no row beside the path): give each its own place.
- Bridge boards: no gap over 14 cm near the centre. Camps and graves: 1.2 m free of new rock.
**Script** `shape.py`, `checks.py`, limits in `shape.LIMIT`.
**Status** tested only in the source project.
