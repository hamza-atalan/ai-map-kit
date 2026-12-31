
# Room check
`scripts/unity/`: `RoomConfig.cs`, `Editor/RoomShots.cs`, `Editor/RoomCheck.cs`. Copy into `Assets/`.
Copy `room_check.example.json` to `room_check.json` in the project root and set your sizes and names
(or point the variable `ROOM_CHECK` to it). Room sizes and object names are all in that file.

```
Unity.exe -batchmode -quit -projectPath P -executeMethod RoomCheck.Run  -logFile check.log
Unity.exe -batchmode -quit -projectPath P -executeMethod RoomShots.Take -logFile shots.log
```
**Before batch mode** look that the editor does not have the project open and that enough RAM is free.
In the exam both went wrong first (project open; 1.8 GB free gave OutOfMemoryException and a crash).
Keep `-logFile` outside `Assets/`: a log written there broke the import and the new shader was not found (pink).
Do not add `-nographics`: pictures need the graphics device.

**RoomCheck** walking (targets reached, outside the room, traps), invisible walls, holes and turned faces.
Each first proves itself: a planted obstacle (`plug`), a planted collider, the ceiling removed, a turned quad.
A collider object `X_collider` must be filled by renderers named `X_...`. Read the report, not only the exit.
**RoomShots** the main camera must be a child of the player; components with `Apply()` are called first.

**Floating parts** `python scripts/floating.py PARTS.npz --structure wall,floor --sample rubble_ --free X,Z`
(numpy, scipy). `--structure`: name prefixes of the fixed shell; `--free`: an empty spot for the self test.

**Not checked** flicker, stretched pictures (see scanner), frame rate.
**Status** `RoomCheck` and `RoomShots` ran in Unity 6000.6 batch mode on a copy of the exam scene (1 January 2027): all
self tests caught their fault, numbers equal the exam's, 11 pictures. Other scenes not tried. `floating.py` ran on the exam's parts.
