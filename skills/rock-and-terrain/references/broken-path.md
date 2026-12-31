# Broken stone path

**Problem** The road looks like new cobblestone or like crumbs.
**Cause** One state everywhere.
**Fix** Own broken slab road; soft changes between sound, scattered and lost. Main path 45 to 60 percent slabs, about a fifth nearly gone (never under 12 percent). Sound at gates. Side paths and footpaths are plain earth. Path stones under a rock are removed; plants keep 1 m from rock bodies.
**Settings** Open air.
**Script** `library.slabs()` reads `assets/slabs.npz` (128 slabs made for this); `build` with `paths`, first path = paved.
**Check** `path_mean` over 45, `path_low` over 12.
**Tried and failed** Ready-made cobblestone.
**Status** tested only in the source project.
