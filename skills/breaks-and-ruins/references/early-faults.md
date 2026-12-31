# Early faults

## 1. Stretched picture
**Problem** Side faces of the hole showed long smeared stripes.
**Cause** A side face got the front face's picture, projected from the front.
**Fix** Side and broken faces are unwrapped on their own surface at real size, with a joint-free stone picture (`_inner.png`, made by the script from the texture's own stones) as a second material.
**Check** `uzama`.

## 2. Thin sharp tips
**Problem** Stone tails ending in needles, like torn paper.
**Cause** The stone's thin tail in the map was cut exactly as it was.
**Fix** Every stone outline is rounded before cutting.
**Check** `sivri`.

## 3. Bent stone faces
**Problem** A broken stone face looked soft and warped, not broken.
**Cause** The break depth was one smooth curved surface.
**Fix** Two or three flat fracture planes that cross; hard edges between them.
**Check** `bukuk`.

## Dropped method: nested rings
**Problem** The hole was built from concentric outlines plus a random stone grid. It looked fake.
**Cause** The rings had nothing to do with the stones in the picture.
**Fix** Scan the picture and remove whole stones (joint-breaking). Do not bring rings back.
Also dropped: a shallow one-stone pocket with thin edges (flat, fake).

**Status** tried on 4 textures.
