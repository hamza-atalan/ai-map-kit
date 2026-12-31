# Walk tools

**Problem** Scale and passability are judged from above; a step, a gap or a floating piece is found late by the user.
**Fix** Two Unity tools in `scripts/unity/`:
- **Preview player** (`MapTools/Preview Player`, then Play): a capsule of the player's size walks the scene, third
  person. Nothing is saved into the scene.
- **Walk path** (`MapTools/Walk Path`): make an object `WalkPath` with waypoint children in order. Reports blocked,
  steps, drops, slopes, floating pieces, overlaps and wall/floor seams; a picture pair per waypoint. Read-only.
**Install** Copy `scripts/unity/` to `Assets/MapTools/` (`Runtime/`, `Editor/`). URP; new or old Input System.
**Settings** `map_tools.json` in the project folder (example: `map_tools.example.json`): player height, radius, step,
slope, jump; object names; `rootName` (empty = all roots); `reportDir` (outside Assets).
Wall, floor and stair are known from the object name (`W1..`, `F1..`, "Wall", "Floor", "Stair").
**Check** `MapTools.Editor.WalkPathTool.SelfTest()` builds known faults from cubes; every line must say PASS.
**Traps** Overlap is a report, not a fault: stones are often sunk into walls on purpose. The path check knows only your
waypoints: a place no waypoint passes is not checked.
**Not included** The source project's inspection light (tied to its lamps).
**Status** Unity 6000.6 URP, batch mode, one test room: compiled; walk self test all PASS; walk report and pictures written (on a room of separate stones it lists many "floating" and "overlap" rows: read them, do not take them as faults). Preview player: compiled only, not tried in Play mode.
