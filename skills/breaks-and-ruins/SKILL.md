---
name: breaks-and-ruins
description: Breaks holes in stone or brick walls along the real joints of the wall texture, with a measured check. Use whenever a wall needs a break, breach, hole, collapsed part, crack, broken parapet, ruined tower or rubble. Run the scripts; do not model a break by hand.
---

# Breaks and ruins

## Three hard rules
1. **A wall break is never modelled by hand or by another method. Run the script.**
2. **The work is not done until `check_break.py` passes** (exit code 0).
3. **A pass is not enough:** look at the result close up and from the side, then show it to the user and wait for the yes.

## Order
Needs Python with numpy and opencv-python. The preview also needs numba. Ask before installing.
Cut breaks only after the wall texture is chosen (skill map-workflow). The wall picture must be laid at real scale.

```
python scripts/stone_map.py WALL_COLOR.png --width 2.0 --out OUT/maps --name NAME
python scripts/break_wall.py OUT/maps/NAME.npz --image WALL_COLOR.png --out OUT/breaks --name NAME --width 5 --height 3 --seed 1
python scripts/check_break.py --selftest OUT/maps/NAME.npz WALL_COLOR.png
python scripts/rubble.py ROOM.json OUT/rubble
python scripts/check_break.py OUT/breaks/NAME.npz OUT/maps/NAME.npz
python scripts/preview.py OUT/breaks/NAME.npz WALL_COLOR.png OUT/preview/NAME
```
1. Stone map (wide painted joints are detected; else `--mask`). Look at the `_map.jpg` picture: every stone outlined? Exit code 2 = warning, do not continue blindly.
2. Break. 3. Test the checks on this map. 4. Check the break. 5. Preview, look, show the user.
On a failure: change `--seed`, `--place X Z` or `--break-width`, run again. Do not edit the mesh by hand.

| Option | Meaning |
|---|---|
| `stone_map --width` | real width of the texture, metres |
| `break_wall --width / --height` | wall width / height, metres |
| `--place X Z` | centre of the break on the wall |
| `--seed` | seed; every break uses its own |
| `--break-width`, `--thickness` | break width, wall thickness (default from stone size) |
| `--heightmap` | optional height map for the stone map |

Exit code 0 = passed. Previews are written as `_front.jpg` and `_side.jpg`.

## Which card when
| Situation | Card |
|---|---|
| any wall break | references/joint-breaking.md |
| stone map looks wrong, new texture | references/stone-map.md |
| reading or testing the check, preview | references/check-and-preview.md |
| hole shows empty space or nothing behind | references/second-course.md |
| result looks fake, stretched, spiky or bent | references/early-faults.md |
| floor break | references/floor-breaks.md |
| cracks, fissures, many breaks in one place | references/cracks-and-variety.md |
| wall top, parapet, tower, castle that looks too whole | references/ruined-tops.md |
| loose stones on the ground | references/rubble.md |

## Known gaps
- A narrow hole reads shallow without side light and rubble (see joint-breaking).
- The bent-face check has a narrow margin.
- The script does not break floors.
- In Unity: tried once in one test room.

Status: the breaking script and its check ran on 4 textures (ashlar, rubble stone, brick, mossy rough stone); 3 of them were used for tuning, so this is not an independent test. After the scripts were moved here they ran end to end (31 December 2026).
