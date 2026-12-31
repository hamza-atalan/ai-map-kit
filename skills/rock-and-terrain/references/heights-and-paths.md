# High faces and path sides

**Problem** A 30 m cliff looks like layers of a cake or a flat wall. Rock runs along a path as a line.
**Cause** A rule for low slopes used high up; the border set by distance to the path.
**Fix**
- Over 12 m use kind `high` (beds 10.5 m thick, bent and tilted); normal beds are 4 m.
- Shape the ground first: shift the rim by 5 m of noise (19 m and 8 m waves), ledges by up to 3.6 m in height, not within 3 m of paths and buildings.
- Path through rock: bays every 6 to 10 m, 2 to 5 m deep, on both sides, in the ground.
- Setback from path `d = 1.5 + 1.5 N(9) + 0.9 N(3.3) + 0.35 N(1.1)`, kept in 0.3 to 3.4 m, decided per 1.6 m block. N(s) = smooth noise, wave s metres.
- First solid thing at one distance for at most 7 m; never more than 5 single stones in a string.
- Small stone heaps `2.2 + exponential(5.5)` m apart; no stone closer to the path than `0.30 + 0.45 size`.
- Keep-out places must not hide bare cliffs (hanging bridge, chain).
**Settings** Free width: main path 4.5 m, side path 2.5 m (project setting).
**Script** `scripts/build.py`, `placement.py`.
**Check** `line` 7 m, `beads` 5, `width_*`, `bare_everywhere`; PLAIN DROP (card checks).
**Tried and failed** Stones to break a row (21 m stayed 21 m; bays gave 9 m).
**Status** tested only in the source project; some rows of 7.5 to 9.5 m were accepted there.
