# Concept and sketch (stages 1-2)

**Problem** A single proposal or an abstract question leads to wasted work. A drawing by the user does not turn into metres.
**Cause** The user chooses by seeing. There is no shared coordinate frame.
**Fix**
- Offer at least 3 small drawings that do not resemble each other, each with a short note. A detail the user dislikes becomes a rule in DECISIONS.
- Do not open with 3-5 abstract questions. Ask only if no drawing and no existing structure give a start; then ask for one rectangle on a screenshot.
- Convert the user's drawing to metres in the frame of the main structure (origin at its door, one axis along its front). Show two layout variants as coloured overlays.
- From other games and references take form ideas only, never colours, models or textures.
- Sizes come from the real files, not from guesses. Measure a pack prefab's direction and size on a plain background; particle bounds mislead.
- A claim like "aligned" needs a printed number, not a render.

**Settings**
- Player metrics (step height, capsule radius, jump, path widths) are project settings: ask or read them, write them into STATE.
- Indoor: a door does not open behind a row of cells or a large object; keep the area in front of each door free; each room has one use readable from the door; alternate narrow, wide, high, low.
- Outdoor: plan "scenery + play area"; every place reachable; no simple ring layout. A bank running beside a path like a wall for a long way is changed in the ground, not covered later.

**Script** none. (The source project used a Unity frame-overlay editor tool; it is not included.)
**Check** Printed residuals for alignment; door and route clearances measured.
**Tried and failed**
- Simple nested ring layout: rejected.
- Box-shaped placement with fixed radius: objects floated.
**Status** tested only in the source project.
