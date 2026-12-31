---
paths: ["Assets/**/Editor/**"]
---
# Rules for generator and tool scripts
Copy to `.claude/rules/` and set `paths` to your own tool folder.

- Generators live in an Editor folder; a component that must sit on a scene object lives outside it.
- One generator per area type; parameters in a preset asset, not hardcoded.
- Entry point is a menu item (or a batch method). Nothing runs on its own.
- A generator creates a new root; it never finds and changes an existing one. Older drafts are switched off and renamed,
  not deleted without asking; anything the user took over or edited is never touched.
- Seeded random only, so that a run can be repeated.
- Register created objects with Undo and wrap a run in one Undo group.
- One name prefix for every created asset and object.
- Never save everything; save only the scene or asset that was changed.
- Preview, screenshot and check tools are read-only: change values in try/finally, restore them, never save.
- A new check is proven by fault injection: put a known fault into a temporary copy, see the check fail, remove the copy
  in the same run.
- Before placing things on terrain, flatten or sample the ground under them so nothing floats or sinks.
