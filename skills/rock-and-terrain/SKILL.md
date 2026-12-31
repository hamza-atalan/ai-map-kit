---
name: rock-and-terrain
description: Natural rocks, cliffs, slopes, laid soil, path sides and broken stone paths for open areas, with a Python builder that measures and repairs its own faults. Use when designing, building or reviewing a terrain step, cliff, rock, mountain side, path side, road paving, earth bank or rotten wood outdoors.
---

# Rock and terrain

Units: metres, z up in the scripts, y up in Unity. Needs Python with numpy, scipy, scikit-image, opencv-python, fast-simplification; ask before installing.
The native part (`scripts/native`) ships as built files; `build_native.py` rebuilds them (needs ziglang).

## Order
1. Ground function, paths, keep-out places. Check the ground design first (a bank running beside a path like a wall cannot be repaired with rocks).
2. Build with `build.solve` (references/running.md). It measures and turns the knob that belongs to each fault.
3. Read the written files back and measure again (references/checks.md).
4. Look yourself: overview and at least 8 random places at 1.7 m, 2 to 4 m from a rock.
5. Show before | after, wait for the yes. First on the highest or hardest place only (skill map-workflow, sample room).

After changing any script: `python scripts/demo.py OUTFOLDER` (2 to 6 minutes) must end without faults.

## Core rules
- The raised ground itself is rock; soil and paths lie on it. Never rocks placed one by one, never stone on stone.
- Few big calm masses first, then some middle rocks, small ones only at the foot.
- A rock lies, it does not stand. Not knife-cut, not melted.
- Nothing follows the path at one distance.

## Which card when
| Situation | Card |
|---|---|
| designing a rocky area, rock looks thrown or lumpy | references/rock-principles.md |
| cliff over 12 m, path through rock, rock lining a path | references/heights-and-paths.md |
| earth heaps, small stones floating | references/earth-and-stones.md |
| where soil, rock and masonry meet; zigzag edges | references/soil-rock-masonry.md |
| melted or knife-cut rocks, black darts and slits | references/sharpness-and-folds.md |
| paving or road of broken slabs | references/broken-path.md |
| what is measured and why | references/checks.md |
| how to call the scripts | references/running.md |
| colours and materials | references/materials.md |

A fault the user finds becomes: a check that catches it, a cure in `build.CURE`, a line in references/checks.md, and `demo.py` still clean.
Status: tested only in the source project (version 2.5). Version 1 passed its checks and still looked wrong.
