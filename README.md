# ai-map-kit

**Every map makes the next one better.**

A Claude Code plugin with skills, scripts and checks for building game maps in Unity with AI.

![A ruined castle on a rock above a broken stone dome](examples/map_castle_and_dome.jpg)

*The map this kit grew out of: a castle, its valley and a four-storey dungeon.
[See all 12 pictures](examples/GALLERY.md)*

## What it does

Claude gets short cards and ready scripts for problems that are easy to get wrong in game maps: breaking a stone wall
along the real joints of its texture, softening and weathering the places where surfaces meet, building rocks, placing
props and light, and checking the result. A new problem becomes a new card and, where possible, a new check.

![A break along the joints of an ashlar wall](examples/2_ashlar_side.jpg)

## The map behind the kit

**This map was not made with one prompt.** It took about two weeks of daily work, more than 300 commits and 140 work
reports: sketches and choices, grey models, walking through every part, throwing work away and building it again.
Claude Code wrote the scripts and built the scene; a person decided what looked right. The skills were written along the
way, each time a problem was solved, and became this kit in the end.

So do not expect a castle from a single sentence. The kit saves you from solving the same problems again. The design,
the choices and the patience are still yours.

| The gate | The cells | The dungeon dome |
|---|---|---|
| ![Stone giants carry a broken balcony above the castle gate](examples/map_gate_giants.jpg) | ![Two floors of barred cells inside the castle](examples/map_cells.jpg) | ![A painted dome with a chandelier](examples/map_painted_dome.jpg) |

**[See all 12 pictures](examples/GALLERY.md)**

Most of the models were generated with our own scripts. Some props, base textures and rock scans come from Asset Store
packs, which are **not** part of this repository: see [credits](examples/README.md#the-map-pictures).

A small room made with the kit itself, using only CC0 textures:

![A stone test room in Unity](examples/7_room_southeast.jpg)

## Install

Inside Claude Code:

```
/plugin marketplace add hamza-atalan/ai-map-kit
/plugin install ai-map-kit@ai-map-kit
```

To try a downloaded copy for one session only: `claude --plugin-dir <folder>`

The shared rules do not load with the plugin. Copy [`templates/CLAUDE.md`](templates/CLAUDE.md) and
[`templates/RULES.md`](templates/RULES.md) to your project root, and `STATE.md`, `DECISIONS.md`, `LESSONS.md` to
`Docs/memory/`. Optional: a [write guard](templates/claude-guard/README.md) and
[rules for tool scripts](templates/rules/editor-scripts.md).

## Quick start

Ask Claude something like:

> I want an enclosed 8 x 8 m stone room in my Unity project. Wall texture `<file>`, floor texture `<file>`.
> Show the grey blockout first. After my yes, break one wall along the joints, run the check and show me a side view.

## The six skills

| Skill | What it does |
|---|---|
| `map-workflow` | stages and approval points, from first sketch to finished map |
| `breaks-and-ruins` | breaks in stone or brick walls along the joints, rubble, check, preview |
| `joins-and-weathering` | wall foot, corners, moss, stains, rust; a ready room shader |
| `rock-and-terrain` | rocks, cliffs, slopes and stone paths, built by Python that measures itself |
| `props-and-light` | placing props, lamp budget, light through walls |
| `check-and-delivery` | walking, holes, turned faces, invisible walls, floating parts, handover |

## Requirements

Built with Unity 6 and URP. Using another version? [Tell us how it went](https://github.com/hamza-atalan/ai-map-kit/issues).

You need Claude Code and Python 3. Install the packages for the parts you use:

| Package | Used by |
|---|---|
| `numpy`, `scipy`, `opencv-python` | breaks, stone map, checks |
| `numba` | break preview |
| `scikit-image`, `fast-simplification` | rock and terrain |
| `embreex` and a C compiler | scene scanner |
| `ziglang` | rebuilding the native library |

## Project status

This is an early release. It grew out of a real map project. Every card has a **Status** line that says how far its
method has been tried.

## Roadmap / Help wanted

- Add floor breaks.
- Make the second stone course behind a break darker, so that it reads as depth.
- Write a generator for the stain and moss masks.
- Try and improve scene export on scenes with terrain.
- Add a macOS build of the native library.
- Try the kit on other Unity and URP versions.

## Contributing

New wall textures, map styles and checks are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md). Changes are listed in
[CHANGELOG.md](CHANGELOG.md).

## License

[MIT](LICENSE). The textures in the example pictures have their own license, and the `map_*` pictures are not under
MIT: see [examples](examples/README.md).

Not affiliated with or endorsed by Anthropic or Unity.

## Prebuilt files

`forms.dll` (Windows x86-64) and `libforms.so` (Linux x86-64) in `skills/rock-and-terrain/scripts/native/` are built
from `forms.c` next to them. To rebuild: `pip install ziglang`, then
`python skills/rock-and-terrain/scripts/build_native.py`. `skills/rock-and-terrain/assets/slabs.npz` is not a program:
it holds the shapes of broken path slabs.
