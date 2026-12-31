# Layout overlay

**Problem** A layout described in words is understood differently by both sides.
**Fix** `FrameOverlay` (in skill check-and-delivery, `scripts/unity/Editor/`) renders the scene from above with a metre
grid; several layouts are drawn side by side on the same picture and the user picks one. Read-only.
**Use** Menu `MapTools/Frame overlay (grid)`, or from code: build `FrameOverlay.Layout` lists of rectangles and lines in
(u, s) metres and call `FrameOverlay.Render(path, u, s, half, pixels, layouts)`. The file must lie under `reportDir`.
`Calibrate` turns pixels of a user's marked screenshot back into metres.
**Settings** `map_tools.json`: `anchorName`, `anchorOffset`, `anchorForward` (+s), `overlayHalf`, `overlayCameraHeight`
(below the ceiling in a closed room).
**Check** `FrameOverlay.SelfTest()`: a marker must show where the mapping says, and a mirrored mapping must not.
**Status** Unity 6000.6 batch mode, one test room: self test passed and the picture was drawn. Layout shapes and `Calibrate` on a real screenshot: not tried with this copy.
