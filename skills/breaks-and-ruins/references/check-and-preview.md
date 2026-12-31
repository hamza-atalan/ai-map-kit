# Check and preview

**Problem** A generator that says "fine" about itself proves nothing.
**Fix** `check_break.py MODEL.npz MAP.npz` draws the faces itself, reads the map again and measures:
| Name | Measures |
|---|---|
| derz | hole edge lies on a joint |
| yarim | no half stone, no sliver |
| bosluk | from 13 directions no empty space, wall inside or back face |
| floating | every stone touches the wall through others |
| uzama | picture not stretched or out of scale; no joint line on side faces |
| sivri | no sharp torn-paper stone tips |
| bukuk | faces of broken and shifted stones are made of flat pieces |

`check_break.py --selftest MAP.npz` first damages a clean break on purpose (ring, half stone, sliver, lip, gap, floating, stretch, sharp tip, bent face) and must catch each one while passing the clean one. If it does not, the check result is worthless.

**Preview** `preview.py MODEL.npz TEXTURE.png PREFIX` writes three pictures: front at eye height, side, and 1 m close. Purple = the back of a face is visible = fault. No normal map. Needs numba (ask before installing).
**Settings** none.
**Rule** The check says "not broken", never "beautiful". Look close and from the side, then show the user.
**Limits** The bent-face limit is 72 percent flat: faulty first-version breaks reached at most 66, the worst good one 75. The margin is small.
**Tried and failed** Trusting a pass without pictures.
**Status** tried on 4 textures (32 breaks of the current method pass; 32 first-version breaks fail the three newer checks).
**Check 8 `yuz`** (broken-off face against its own stone): brightness 68 to 98%, colour distance at most 7, fine
detail at least 45%. Needs the wall picture: taken from the `.mtl`, or third argument; for `--selftest` add the picture
after the map. Planted: a flat light face and a face twice too dark. Brick passes detail with little room (47%).
