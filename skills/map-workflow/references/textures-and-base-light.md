# Textures and base light (stage 4)

**Problem** Ready textures look new, flat and repeated. Floor and wall differ in colour and brightness.
**Cause** The picture is clean and its mix is baked in. Surfaces were tuned separately. Stains tuned before base light are wrong.
**Fix**
- Choose wall, floor and rock pictures and the base light together; the base light comes before any darkening.
- Use one stone language for connected places; inside and outside of a building match.
- Age plain textures by painting from maps (stain, moss, wear), not by picking a "dirty" picture.
- Compare floor and wall in equal light. If two walls differ, look for an extra light first, never compensate in a material value.

**Settings** (starting values, approved in one project)
| Value | Target |
|---|---|
| floor brightness / wall brightness | 0.65 to 0.95 |
| hue difference | under 8 degrees |
| saturation difference | within 20 percent |
- Enclosed: a floor right under a fire may be brighter.
- Open sky: match the main game's sun and palette; keep a switch to compare with a neutral look.
- New pictures: power-of-two size, mipmaps, masks linear.

**Script** none included.
**Check** Measure four wall directions before and after. Nothing temporary (inspection light) in the scene when judging.
**Tried and failed**
- Cut-stone floors, ready cobblestone, large hewn blocks: rejected for an old place.
- Half a palette, strong or light painted effect: rejected.
**Status** tested only in the source project; the numbers were not tried on other textures.
