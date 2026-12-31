---
name: check-and-delivery
description: Checks a 3D game scene for holes, turned faces, flicker, floating parts, stretched pictures, traps and invisible walls, proves the checks on planted faults, and prepares a package for delivery. Use before saying any stage is done, after every import or rebuild, when a fault was found by the user, and when handing the map to someone else.
---

# Check and delivery

## Rules of checking
1. A check counts only after it caught a fault planted on purpose, and stayed silent on a sound sample.
2. Passed checks and a bad look mean a check is missing. A new kind of fault first becomes a check, then a repair.
3. Run all old checks again every time, with the same meter, against the last accepted state.
4. A check that skips places must say which.
5. The user walks the map. That is a check too.

## Order (end of every stage, and before delivery)
1. Prove the checks (self test). 2. List what the change touched. 3. Run all checks. 4. Draw every new finding and look at it. 5. Walk and drop test. 6. Report what failed and what was not checked. 7. Deliver.

## Which card when
| Situation | Card |
|---|---|
| writing or trusting a check | references/proving-checks.md |
| running the included scanner | references/scanner.md |
| Unity batch checks and pictures of a room, floating parts | references/room-check.md |
| looks fine from above, wrong in game | references/look-like-player.md |
| holes, floating parts, things inside stone, inside-out meshes | references/surface-faults.md |
| player gets stuck, falls out, hits invisible walls | references/falls-and-walks.md |
| heavy check froze the editor, frame rate | references/performance.md |
| walking the map in Play, checking a path | references/walk-tools.md |
| exporting a Unity scene for the scanner | references/scene-export.md |
| measuring frame rate per setting (URP) | references/fps-lab.md |
| handing over the map | references/delivery.md |
| values lost, scene seems broken after a test | references/editor-state.md |

## Scripts (partial tool)
`scripts/scan.py` scanner, `contact.c` contact search, `scene_io.py` part and export reader, `test_scan.py` self test, `capsule.py` + `capsule.c` player capsule. 
`floating.py` light floating-part check; `unity/` batch checks and pictures, walk tools, scene export, FPS lab (see the cards).
**Not included:** the pit search, the change comparison and the export validator (tied to one project). The scanner reads meshes you give it or a scene export.

Status: the methods were tested only in the source project. The copied scripts were edited to drop project names; after that the scanner and the capsule test were run on Linux and passed their self test (31 December 2026).
