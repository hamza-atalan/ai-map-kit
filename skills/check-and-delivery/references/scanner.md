# Scanner

**Needs** Python with numpy, scipy, embreex; a C compiler. Ask before installing.
Build once, inside `scripts/`:
```
gcc -O3 -march=native -ffast-math -shared -fPIC -o libcontact.so contact.c -lm
gcc -O3 -march=native -ffast-math -shared -fPIC -o libcapsule.so capsule.c -lm
python test_scan.py     # must end with "SELF TEST PASSED" (self test passed)
python capsule.py         # capsule self test
```
**Use** Make one `scene_io.Part` per mesh (`name, path, V, F, UV, mat, own`; y up, triangles clockwise from the front), then `w = scan.World(parts, mat=, cull=, shader=)`. `test_scan.py` shows every call. `scene_io.Scene(folder)` reads the format written by the scene export (references/scene-export.md); `SCENE_CULL_OFF=name1,name2` marks two-sided shaders.
| Function | Result name | Meaning |
|---|---|---|
| backs | back face | back face seen first (hole, turned face) |
| under | outside world | ray leaves the world downward |
| flicker | overlapping faces | two faces in one plane |
| hangs | floating | part touches nothing |
| buried | inside stone | wood or iron inside stone |
| picture | stretched picture, picture scale, steep soil picture | stretched or off-scale picture |
| barrier | invisible barrier, walk through, floor offset | collider and drawing disagree |
| slots | floor slot | narrow slot in a floor |

**Settings** Material names to skip or treat as stone are arguments. Player size (radius 0.35, height 1.8) is a constant in `capsule.c`: change it to the project's.
**Traps** A doubled back side is not an open back. For double faces, count the part's own triangles too. World-projected materials give false stretch alarms. z-up data: swap y and z AND reverse triangle order.
**Status** run on Linux after copying, self test passed (31 December 2026); otherwise used only in the source project.
