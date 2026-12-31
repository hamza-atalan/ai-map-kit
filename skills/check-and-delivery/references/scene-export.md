# Scene export

**Problem** Heavy fault searches freeze the editor.
**Fix** `scripts/unity/Editor/SceneExport*.cs` writes the saved, open scene to plain files in small steps; the scanner
reads them outside Unity (`scene_io.Scene(folder + "/")`). Read-only.
**Use** Menu `MapTools/Scene Export/Start`, or batch: `-executeMethod MapTools.Editor.SceneExport.Batch`.
Output: `SceneExport/all/<date>/`. Stop and Resume are in the same menu.
**Settings** `map_tools.json`: `scenePath`, `exportDir`, `skipRootSuffixes`.
**Files** (Unity space, y up)
| File | Holds |
|---|---|
| manifest.json | format "map-scene-export" 1, counts, sha256 of every file |
| objects.jsonl | id, path, matrix (3x4), renderer (mesh, materials), colliders |
| meshes.jsonl + geo_NNN.bin | per mesh: chunk, offsets of position, normal, uv0, color, index |
| materials.jsonl, textures.jsonl | shader, cull, values; texture size and asset path |
| lodgroups.jsonl, lights.jsonl, markers.jsonl | LOD levels, lamps, start point and waypoints |
| terrain.json + .f32 / .u8 | terrain (`null` if none); trees.jsonl |

**Check** `manifest.json` `counts` and `scene` are counted separately: renderers must agree.
**Traps** Not written: grass, particles, skinned meshes. Textures are named by asset path, not copied (except generated ones).
**Not included** Splitting by map section and the round-trip proof (needed the source project's layout and JSON reader).
**Status** Unity 6000.6 batch mode, one test room without terrain: exported; `scene_io.py` read it (430 drawn parts, as the manifest says). The full scanner was not run on it (no embreex). Terrain, trees and LOD export: tried only in the source project's version.
