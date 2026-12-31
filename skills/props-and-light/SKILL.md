---
name: props-and-light
description: Places decoration, props, doors, bars and fire lamps so routes stay free, nothing floats and light does not leak through walls. Use when decorating or lighting a room or area, when light shows through walls or draws a line at a doorway, when lamps cost too many frames, or when props float, sink or block the way.
---

# Props and light

## Order
1. Routes first: mark door lanes and walk paths as keep-out.
2. Big things (lamps, doors, bars), then props against walls, then small details.
3. Sizes come from the real files; place wall things against the real wall face.
4. Judge only in play light, with no temporary light in the scene.
5. Show before | after, wait for the yes. Then run checks (skill check-and-delivery).

## Which card when
| Situation | Card |
|---|---|
| light appears behind a wall | references/light-through-walls.md |
| coloured or hard line at a doorway, spill from next room | references/doorway-light.md |
| white glare, one wall brighter, previews left in the scene, interior not dark | references/judging-light.md |
| too many lamps, weak stairs, lamp halo | references/lamp-budget.md |
| prop floats, blocks the way, invisible collider | references/placing-props.md |
| bars, doors, cells | references/bars-and-doors.md |
| webs, bones, wax, cloth, statues | references/set-dressing.md |

`shaders/`: door_light, lamp_shadow. `scripts/`: LampDistanceBake.cs (Editor), LampShadowData.cs. Placement has no script.
Status: tested only in the source project; the generic code has not been compiled in Unity.
