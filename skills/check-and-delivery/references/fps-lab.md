# FPS lab

**Problem** "It is faster now" without numbers; settings changed in the real pipeline asset and forgotten.
**Fix** `scripts/unity/Runtime/FpsLab.cs` and `Editor/FpsLabEditor.cs` (URP): fixed viewpoints, one switch at a time on
copies of the pipeline asset, off and on measured in turn, CSV out, comparison pictures with time stopped.
**Use** `fps_places.json`: `{"places":[{"name":"gate","eye":{"x":0,"y":1.7,"z":0},"target":{"x":0,"y":1.7,"z":5}}]}`.
In Play mode: `FpsLabEditor.Start(new FpsLab.Config { places = FpsLabEditor.Places(), variants = new(FpsLabEditor.Switches), output = FpsLabEditor.Raw })`.
Player build: `FpsLabEditor.Build()`, then start it with `-fpslab places.json -fpsout result.csv`.
**Settings** frames, repeats, warm-up in `FpsLab.Config`; switches in `FpsLab.Apply`.
**Traps** Editor numbers are not player numbers. Runs differ by 10 to 20 percent: repeat. The AO switches reach into
URP's private fields and may break with another URP version.
**Not included** The source project's viewpoint list, frame cap and shadow-distance helpers (tied to its scenes).
**Status** the generic version only compiled (Unity 6000.6); not run. The source version was used once in the source project.
