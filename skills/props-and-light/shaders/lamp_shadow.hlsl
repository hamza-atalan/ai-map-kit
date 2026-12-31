// Fire light stops at the first wall, floor or stair, without real-time shadow maps: every lamp has a small baked
// distance map (octahedral). Bake with scripts/LampDistanceBake.cs. Settings: references/light-through-walls.md
// All data are globals set by the component LampShadowData; without it (_LampOn = 0) everything is as before.
// URP: include after Lighting.hlsl.
#ifndef LIGHT_LAMP_SHADOW_INCLUDED
#define LIGHT_LAMP_SHADOW_INCLUDED

TEXTURE2D_FLOAT(_LampAtlas);  SAMPLER(sampler_LampAtlas);   // distance in metres; point filter, clamp
TEXTURE3D(_LampId);                                          // lamp number + 1 of the cell a lamp stands in; 0 = none
float4 _LampMin;      // xyz corner of the id grid, w = 1 / cell size
float4 _LampTile;     // x tile in texels, y tiles per row, z 1 / atlas width, w 1 / atlas height
float4 _LampDim;      // xyz cells of the id grid
float _LampOn;

float2 Light_Oct(float3 d)          // standard octahedral mapping of a direction
{
    d /= abs(d.x) + abs(d.y) + abs(d.z);
    float2 o = d.y >= 0.0 ? d.xz : (1.0 - abs(d.zx)) * float2(d.x >= 0.0 ? 1.0 : -1.0, d.z >= 0.0 ? 1.0 : -1.0);
    return o * 0.5 + 0.5;
}

// 1 = the lamp sees the place, 0 = a wall stands between. n = geometric normal. Multiply the light colour with it.
float Light_LampReach(float3 lamp, float3 p, float3 n)
{
    if (_LampOn < 0.5) return 1.0;
    int3 cell = (int3)floor((lamp - _LampMin.xyz) * _LampMin.w);
    if (any(cell < 0) || any(cell >= (int3)_LampDim.xyz)) return 1.0;
    int id = (int)round(LOAD_TEXTURE3D(_LampId, cell).r * 255.0) - 1;
    if (id < 0) return 1.0;
    float reachLen = distance(p, lamp);
    float3 d = p + n * (0.05 + 0.022 * reachLen) - lamp;                 // a little off the surface: a texel covers more of it reachLen away
    float dist = length(d);
    float tile = _LampTile.x;
    int perRow = (int)_LampTile.y;
    float2 corner = float2(id % perRow, id / perRow) * tile;
    float2 t = Light_Oct(d / max(dist, 1e-4)) * (tile - 6.0) + 3.0;   // 3 texels of border on each side (baked)
    float bias = 0.05 + 0.012 * reachLen;
    // four gathers = 4 x 4 texels with smooth weights: soft edge, wider with the distance
    float2 base = floor(t - 0.5), f = t - 0.5 - base;
    float2 px = _LampTile.zw;
    float2 c0 = (corner + base) * px;                                // corner between texel (base - 1) and (base)
    float4 a = step(dist - bias, GATHER_RED_TEXTURE2D(_LampAtlas, sampler_LampAtlas, c0));
    float4 b = step(dist - bias, GATHER_RED_TEXTURE2D(_LampAtlas, sampler_LampAtlas, c0 + float2(2, 0) * px));
    float4 c = step(dist - bias, GATHER_RED_TEXTURE2D(_LampAtlas, sampler_LampAtlas, c0 + float2(0, 2) * px));
    float4 e = step(dist - bias, GATHER_RED_TEXTURE2D(_LampAtlas, sampler_LampAtlas, c0 + float2(2, 2) * px));
    // gather order: x (0,1)  y (1,1)  z (1,0)  w (0,0). columns -1, 0, 1, 2 with weights 1-f, 1, 1, f
    float4 wx = float4(1.0 - f.x, 1.0, 1.0, f.x), wy = float4(1.0 - f.y, 1.0, 1.0, f.y);
    float s = wy.x * (a.w * wx.x + a.z * wx.y + b.w * wx.z + b.z * wx.w)
            + wy.y * (a.x * wx.x + a.y * wx.y + b.x * wx.z + b.y * wx.w)
            + wy.z * (c.w * wx.x + c.z * wx.y + e.w * wx.z + e.z * wx.w)
            + wy.w * (c.x * wx.x + c.y * wx.y + e.x * wx.z + e.y * wx.w);
    s /= 9.0;
    return s * s * (3.0 - 2.0 * s);
}
#endif
