// Stains that never repeat, and large tone variation. Settings: references/stains-and-tiling.md
#ifndef JOIN_STAINS_INCLUDED
#define JOIN_STAINS_INCLUDED

#include "join_noise.hlsl"

// large light and dark fields; multiply the albedo with it. n = JoinNoise(q, 22.857).r
float Join_Macro(float n) { return lerp(0.62, 1.12, saturate((n - 0.3) / 0.4)); }

// s = stain map value (0.72 = neutral); multiply the albedo with the result
float Join_StainFactor(float s, float strength) { return max(0.15, 1.0 + strength * (s - 0.72)); }

// One picture over the whole floor plan, not tiled. px = ddx(p), py = ddy(p). Sample with SAMPLE_TEXTURE2D_GRAD.
float2 Join_FloorUv(float3 p, float3 px, float3 py, float2 mapMin, float mapSize, out float2 gx, out float2 gy)
{
    gx = px.xz / mapSize; gy = py.xz / mapSize;
    return (p.xz - mapMin) / mapSize;
}

// One picture for all walls. mapSize = metres (width, height), bottomY = world height of its lower edge.
// Each wall plane gets its own strip by an offset (197.77 m), faces along x start half a width further.
// cell and shift as JOIN_CELL / JOIN_CELL_SHIFT in wall_foot: a plane on the tie always goes down, so no dotted pattern.
float2 Join_WallUv(float3 p, float3 n, float3 px, float3 py, float2 mapSize, float bottomY, float cell, float shift,
                   out float2 gx, out float2 gy)
{
    bool alongX = abs(n.z) > abs(n.x);                              // the face looks along z
    float u = alongX ? p.x + 197.77 * floor(p.z / cell + shift) : p.z + 0.5 * mapSize.x + 197.77 * floor(p.x / cell + shift);
    // gradients from the position, without the offset: no seam line where it jumps
    gx = float2(alongX ? px.x : px.z, px.y) / mapSize;
    gy = float2(alongX ? py.x : py.z, py.y) / mapSize;
    return float2(frac(u / mapSize.x), (p.y - bottomY) / mapSize.y);
}
#endif
