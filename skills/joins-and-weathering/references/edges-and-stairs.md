# Edges and stairs

**Problem** Corners and edges look like boxes or cut with a knife. Steps look made of loose parts.
**Cause** Flat mesh edges; separate pieces.
**Fix**
- Sink wall stones and a 2 to 6 cm low relief into every outer edge; the picture is projected in world space so it lines up.
- Stones modelled onto a flat wall face stick out and are heavy: on flat faces no, on edges yes.
- Each step is one body with a worn edge. Steps and corners get no bare paving.
**Settings** Step height: the player setting (project STATE).
**Script** none included (the source relief tool is bound to its stone map and castle).
**Check** Every embedded stone touches the wall (nothing floats). Walk the stairs.
**Tried and failed** Protruding stones on flat walls; steps built from parts.
**Status** tested only in the source project; depends on the texture's stone map.
