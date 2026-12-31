# Performance

**Problem** A check froze the editor for an hour; long calls cut off; frame rate unknown.
**Cause** Triangle-by-triangle loops; calls over about 300 s; promises without measuring.
**Fix**
- Try on one room first, write the expected total, split steps over 60 s.
- Long work: queue it and write the result to a file. Mesh edge keys as tuples, not packed integers.
- Measure frame rate twice in one session, before and after; runs differ by 10 to 20 percent.
- Detail levels; broken stones cast no shadow; small edge stones drop out at distance; flat pictures with relief instead of dense meshes.
**Settings** none.
**Script** none included.
**Check** Numbers in the report, or "not measured".
**Tried and failed** DOTS shader (no gain); GPU occlusion and DX12 (slower) in that project.
**Status** weak: no clean measurement of the delivered map exists.
