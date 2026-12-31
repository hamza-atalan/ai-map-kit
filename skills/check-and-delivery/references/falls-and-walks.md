# Falls and walks

**Problem** The player falls into a pocket and cannot return; sinks into a stair side; a lip over 30 cm; "reached the point" but the road was broken.
**Cause** Unturned cavity, narrow gap, collider only on the ramp; only endpoints checked.
**Fix**
- Throw a real capsule over every rim; it must find the way back walking, then jumping. Close pockets with rock, then compare with the state before (a new one may appear, a door may close).
- Walk each path, bridge, stair and tower along itself, both ways.
- No invisible barriers: only visible railings stop the player.
- Stair side walls get their own collider; top faces up, no lip.
**Settings** Step, jump, radius: project settings.
**Script** `capsule.py` (capsule). Walk and pit search not included.
**Check** No pocket, no fall out of the world, no gap.
**Tried and failed** Single rays (slip past ledges); grid way-back counting (many false alarms: confirm with the capsule); a check whose boundary ended before the area did.
**Status** weak: 40 pockets and one world-exit remained at one stage.
