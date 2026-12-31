# Floor edges and thresholds

**Problem** A slit along a floor edge; a floor ends on soil in a straight line; indoor and outdoor ground mix at a door; two faces in one plane flicker.
**Cause** An edge moved and the neighbour did not; the border was never defined; same height twice.
**Fix**
- Cut exactly on the joint line and give the lower neighbour a tongue underneath; if an edge moved, move the joint with it.
- Loose stones and soil overlap the paving; at a connection one thin ground cover that starts on the paving, difference at most 2 cm.
- Foundations go down to the real ground. A road ends in washed soil and sunken slabs.
- The threshold belongs to the indoor floor; soil, grass and rock stop outside or lie on it only as a thin uneven drift. Daylight fades softly.
- Same plane twice: drop the extra face, or lower the terrain about 5 cm.
**Settings** Open: terrain height steps may force more than 5 cm (5.5 in the source).
**Script** none included.
**Check** Rays along the joint; double-face search and floor-slot search (`scan.flicker`, `scan.slots`, skill check-and-delivery).
**Tried and failed** Building soil as solid blocks.
**Status** tested only in the source project; the threshold rule has no check.
