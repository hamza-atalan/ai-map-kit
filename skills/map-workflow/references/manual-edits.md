# Manual edits

**Problem** The user's hand edits are overwritten, or removed things come back after a re-import.
**Cause** The generator writes everything from scratch.
**Fix**
1. Find the last AI commit and diff scene and prefabs since then.
2. Classify each change:
   - deliberate (moved a group, added or removed objects, repainted terrain): keep, never call it a mistake;
   - possibly accidental (rotation under 2 degrees, move under 5 cm, piece off its grid, buried or floating, overlapping duplicate): list and ask: fix all / choose / leave.
   - unsure: treat as deliberate and mention it.
3. From deliberate edits propose at most 3 general rules; write only the approved ones.
4. Then continue the original task without undoing any deliberate change.

**Settings** none.
**Script** none (git diff).
**Check** No user change reverted without explicit approval. Note pieces removed by hand so a rebuild does not return them.
**Tried and failed**
- Never measured. There is no automatic check; in the source project a floor rebuild still brought back hand-removed stones.
**Status** weak.
