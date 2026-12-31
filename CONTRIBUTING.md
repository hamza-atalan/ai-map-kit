# Contributing

Nothing is added without proof. A change goes in this order:

1. **A new problem.** Something went wrong in real work. Write what was seen, not what might happen.
2. **A card.** In the skill's `references/`, at most 50 lines: Problem, Cause, Fix, Settings, Script, Check, Status.
   The skill's `SKILL.md` gets one line that leads to it.
3. **A check that catches a sample broken on purpose.** Show it failing on the bad sample and passing on a sound one.
   Where no check is possible, write that on the card.
4. **The old checks still pass**, run again with the same meters (`check_break.py --selftest`, `test_scan.py`,
   `WalkPathTool.SelfTest()`, `FrameOverlay.SelfTest()`, the room checks). Name the ones you could not run.
5. **`CHANGELOG.md` and the version** in `.claude-plugin/plugin.json` go up.

"Tried" means you ran it; say on which versions. Otherwise write "not tried". Unknown stays "unknown".
Do not add store assets or anything made from them, another project's values, personal names or computer paths.
