# Iron and rust

**Problem** Iron looks new, or rust is one flat orange.
**Cause** One value everywhere.
**Fix**
- Rust strength random between 0.18 and 0.65, light to medium.
- Rust runs onto the stone below.
- Hand-forged wobble; some pieces bent or broken.
**Settings** (same indoors; outdoor unknown)
- amount 0.18 to 0.65 comes from `Join_RustPlace`: 0.55 of it per object, 0.45 drifting over 9 m. +0.08 on top sides.
- 0.06: softness of the rust edge. 0.35 to 0.60: share of light orange. Metallic 0.55 bare, 0 rust; smoothness 0.45, 0.10.
**Script** `shaders/rust.hlsl`.
**Picture you supply** (none included): linear, repeating 1 m tile; R = rust order with equal spread of values,
G = patches of 7 cm, B = grain of 2 cm; plus a normal map of pits and scales.
objectRandom: give your own per-object value. The source used a widely copied one-line random number that is not
ours, so it was left out.
**Check** By eye.
**Tried and failed** Even orange rust.
**Status** looks tuned only in the source project; the include files compiled unmodified in Unity 6000.6 in one exam room.
Bar thickness and doors: skill props-and-light.
