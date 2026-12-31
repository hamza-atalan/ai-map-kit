# Running the builder

Run from `scripts/` (or add it to `sys.path`).
```
import build, library
sc, measured, *_ = build.solve(height, box, paths, build.NEW, big_rocks, library.slabs(), small=library.own(), keep_out=grid, no_pave=grid)
```
- `height(x, y)`: numpy arrays in, z out; the ground as the engine draws it.
- `box`: (x0, x1, y0, y1). `paths`: [(polyline, half width)], first = paved.
- `big_rocks`: dict name -> (V, F). Without project rocks use `library.own()`; `library.unity_kit(json)` reads a project's own rock package.
- `keep_out`: graves, camps, walls, bridges, fires. `no_pave`: bridges.
- A fault without a cure stops the loop: show the user the place and ask.
- Over 6 ha: blocks of about 250 m with 10 m overlap; one block took 5 to 8 minutes.
- Export: three detail steps (100 / 34 / 9 percent), `facet.mend` on each, 20 m tiles with a 10 cm flap.
- `demo.py OUTFOLDER`: starts from bad settings, must end with no fault. Writes `demo.obj`.
- `earth_bank.py FOLDER`, `wood.py FOLDER`: draw bank soil and rotten board pictures.
**Status** imports and data load were checked after copying; the demo was not re-run here.
