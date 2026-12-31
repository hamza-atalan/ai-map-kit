// Rust on iron. All colours linear. Settings: references/iron-rust.md
// rust = triplanar sample (1 tile = 1 m, blend width about 0.45) of a linear, repeating picture:
//   R = rust order, equalised: R > 1 - amount covers exactly "amount" of the surface; G = patches (7 cm); B = grain (2 cm)
// Normal map (pits and scales): strength 0.6 on the rust (k), 0.3 on the bare iron, added to the model's normal map.
// q = position the rust sticks to: (object position * object scale) + object origin in the world * 1.7.
//     Same model, other place = other rust; a door leaf that swings keeps its rust.
#ifndef JOIN_RUST_INCLUDED
#define JOIN_RUST_INCLUDED

// one value per object (objectRandom 0..1, from a material property or your own hash of the object origin)
// plus a slow drift inside long railings
float Join_RustPlace(float objectRandom, float3 q, TEXTURE2D_PARAM(noiseMap, smp))
{
    float s = SAMPLE_TEXTURE2D_LOD(noiseMap, smp, (q.xz + q.y * 0.61) / 9.0, 0).r;
    return saturate(0.55 * objectRandom + 0.45 * saturate((s - 0.3) / 0.4));
}

// place = Join_RustPlace, up = world normal y
void Join_Rust(float3 rust, float place, float up, out float3 albedo, out float metallic, out float smoothness, out float k)
{
    float amount = lerp(0.18, 0.65, place) + 0.08 * saturate(up);                                      // water stays on top sides
    k = smoothstep(1.0 - amount - 0.06, 1.0 - amount + 0.06, rust.r);
    float3 iron = lerp(float3(0.016, 0.015, 0.015), float3(0.050, 0.046, 0.044), rust.g);
    float3 dark = lerp(float3(0.026, 0.011, 0.007), float3(0.058, 0.023, 0.012), rust.b);
    float3 lite = lerp(float3(0.085, 0.034, 0.014), float3(0.150, 0.068, 0.028), rust.b);
    float m = smoothstep(0.46, 0.60, 0.55 * rust.g + 0.45 * rust.b) * lerp(0.35, 0.60, place);
    albedo = lerp(iron, lerp(dark, lite, m), k);
    metallic = lerp(0.55, 0.0, k);
    smoothness = lerp(0.45, 0.10, k);
}
#endif
