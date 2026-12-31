---
name: map-workflow
description: Plans and runs a game-map job in 10 stages with user approval points. Use when starting a new 3D level or map, planning layout or a grey blockout, choosing surface textures, building a sample room, splitting work into packages, or keeping STATE/DECISIONS/LESSONS notes. Indoor and outdoor. Not for breaks, rocks, props or final checks (they have their own skills).
---

# Map workflow

Stages are the same for every theme; only what gets decorated changes. A stage is not left until its check passes. Methods are split by problem, not by indoor/outdoor: enclosed or open is only a setting.

| # | Stage | Result | User approves | Skill or card |
|---|---|---|---|---|
| 1 | Concept | 3 or more different sketches | picks one | references/concept-and-sketch.md |
| 2 | Sketch and size | plan, heights, routes | yes | references/concept-and-sketch.md |
| 3 | Grey blockout | walkable empty map; breaks only marked | walks it | references/graybox.md |
| 4 | Textures and base light | wall, floor, rock pictures | yes | references/textures-and-base-light.md |
| 5 | Sample room | one finished spot, 6 to 8 m | **the most important yes** | references/sample-room.md |
| 6 | Breaks and cracks | cut along joints, filled behind | | skill breaks-and-ruins |
| 7 | Joins | wall-floor, wall-wall, wall-ground | | skill joins-and-weathering |
| 8 | Weathering | darkening, stains, moss | yes | skill joins-and-weathering |
| 9 | Props and light | decoration that keeps routes free, lamps | yes | skill props-and-light |
| 10 | Check and delivery | holes, floating parts, walk, package | final walk | skill check-and-delivery |

Terrain and rock work in stages 3 to 8 goes to the skill rock-and-terrain.

## Order of a session
1. Read the project's STATE file. Read only the DECISIONS heading you need. Read LESSONS before writing a package or a check. Templates: references/memory-templates.md.
2. Find the current stage. Do not skip ahead.
3. If the user may have edited the scene by hand: references/manual-edits.md first.
4. Split the work into packages: references/package-flow.md.
5. Show before building anything that changes the look, then wait for the yes.
6. At the end rewrite STATE, add decisions and lessons, commit.

## Which card when
| Situation | Card |
|---|---|
| new map, new area, unclear wish | concept-and-sketch |
| layout, sizes, routes, a big change of plan | graybox |
| the user has to pick a layout on a top view | layout-overlay |
| surfaces look new, flat, repeated, or wall and floor do not match | textures-and-base-light |
| a method is about to be spread over the whole map | sample-room |
| long job, several steps, Unity import | package-flow |
| regenerating something that already exists | manual-edits |
| new project, or notes are missing | memory-templates |

Status of this skill: tested only in one project. The sample-room step was added afterwards and never applied.
