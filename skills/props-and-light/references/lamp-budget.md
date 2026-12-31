# Lamp budget

**Problem** Frame rate drops; stairs stay dark; lanterns invisible at night; a chandelier draws a white ring.
**Cause** Ranges overlap (doubling range: 153 to 75 fps in one place); sparse bright lamps; own light hits own body.
**Fix**
- Cap active lamps (about 180 in the source dungeon; pipeline limit about 256). New flames come without a real light.
- For softness move the lamp away from the surface; long range only on a single lamp.
- Soft, far-reaching lamps; regular wall torches on stairs; warm fire types chosen by place.
**Settings** Second colours need a story reason; no blue or magic glow (that project's taste).
**Script** none included.
**Check** Count lamps; measure frame rate before and after in one session, twice.
**Tried and failed** Raising range; iron-post lantern, candelabrum, standing torch, wall lantern (rejected by the user).
**Status** weak: weak lanterns at night and the chandelier halo were never solved.
