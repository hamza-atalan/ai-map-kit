# Memory templates

Keep three small files in the project (for example `Docs/memory/`). Write what the code and git do not say.

## STATE.md (at most 40 lines, rewritten at the end of every package, same commit)
```
# STATE: where we are
Updated: <date>, package <name> (<report file>)
## The scene          main scene, roots in use, backups that must not be edited, menus that must not run
## Now                what is being done, what waits for the user
## Next               ordered list
## Known faults, accepted for now
## Player settings    step, radius, jump, path widths (ask if unknown: write "unknown")
## Waiting for the user
```
Finished things leave this file; git and reports keep them.

## DECISIONS.md (read only the heading you need; a new decision replaces the old line)
```
# DECISIONS: what the user chose
## Taste, for every design     likes, rejections ("no lines, bands, repeats")
## Look                        light, palette
## <topic: rock, roads, walls, story, layout>
- <decision> (<date>)
```

## LESSONS.md (at most 40 lines; read before writing a package or a check)
```
# LESSONS: faults that cost a second attempt
## Checks
- <what was missed> -> <what the check does now>
## Geometry
## Engine
- Failed, do not try again: <method> (<why>)
```

**Rules**
- Unknown is written as "unknown", never guessed. Say where each fact comes from.
- A lesson enters only for a fault that cost a second attempt; propose it, the user adds rules to skills.
**Status** tested only in the source project.
