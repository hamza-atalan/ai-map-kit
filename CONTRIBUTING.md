# Contributing

Help is welcome, also from first-time contributors. Ideas to start with:

- **New wall textures:** try the stone map and break scripts on another stone or brick wall, and report or fix what fails.
- **New map styles:** cards for a kind of map the kit does not cover yet.
- **New checks:** catch a fault that today is found only by eye.

The open jobs are listed under "Roadmap / Help wanted" in the [README](README.md).

## Found a bug or have an idea?

[Open an issue](https://github.com/hamza-atalan/ai-map-kit/issues/new/choose). For a bug, add a picture and say what
you used (Unity, URP, Python versions).

## Sending a change

1. For a larger change, open an issue first, so that nobody does the same work twice.
2. Fork the repository and make a branch from `main`.
3. Make your change. One pull request, one subject.
4. Open a pull request against `main` and fill in its template.

## The rule: a card and a check

Nothing about a method is added without proof.

1. **A real problem.** Something went wrong in real work. Write what was seen, not what might happen.
2. **A card** in the skill's `references/`, at most 50 lines: Problem, Cause, Fix, Settings, Script, Check, Status.
   The skill's `SKILL.md` gets one line that leads to it.
3. **A check that catches a sample broken on purpose.** Show it failing on the bad sample and passing on a sound one.
   Where no check is possible, write that on the card.
4. **Run the old checks again** (`check_break.py --selftest`, `test_scan.py`, `WalkPathTool.SelfTest()`,
   `FrameOverlay.SelfTest()`, the room checks). Name the ones you could not run.
5. **Update [CHANGELOG.md](CHANGELOG.md)** and raise the version in `.claude-plugin/plugin.json`. A change that only
   edits a README needs no new version.

"Tried" means you ran it; say on which versions. Otherwise write "not tried". Unknown stays "unknown".

## What we cannot accept

- Asset store files, or anything made from them.
- Other people's content that you have no right to give under MIT.
- Values from someone else's project, personal names or computer paths.

Textures used in example pictures must have a free license; name the source in [examples](examples/README.md). The
`map_*` screenshots of the original map are the only exception.

## License

By sending a contribution you agree to give it under the [MIT license](LICENSE).
