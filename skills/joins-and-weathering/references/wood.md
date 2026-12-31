# Old wood

**Problem** Wood shows comb-tooth marks; new or oddly coloured wood.
**Cause** Thousands of equal scratches across the grain.
**Fix** Grain along the board. Blackened, thinned, rotten in places; decay and cracks only along the grain.
**Settings** none.
**Script** `wood.py` in skill rock-and-terrain (`scripts/wood.py OUTFOLDER`): draws a rotten board picture from nothing.
**Check** `checks.comb_marks(picture)`, limit 0 (was 4.26 before the fix).
**Tried and failed** Short dark marks across the grain.
**Open** In the source project wood still reads reddish and the outer face of one door grey without light; unsolved.
**Status** tested only in the source project, with its own drawn texture.
