// Wall foot, inner corners and grit on the floor. Settings and meaning of the numbers: references/wall-foot-settings.md
// Colours are linear. p = position in metres (the space the maps were made in), n = geometric normal,
// q = metres on the surface plane (wall facing z: p.xy, wall facing x: p.zy, floor: p.xz).
#ifndef JOIN_WALL_FOOT_INCLUDED
#define JOIN_WALL_FOOT_INCLUDED

#include "join_noise.hlsl"

#ifndef JOIN_CELL                 // wall planes this far apart get another noise pattern (grid of the source map)
#define JOIN_CELL 2.0
#define JOIN_CELL_SHIFT 0.70
#endif
#ifndef JOIN_WALL_RADIUS          // must match contact_maps.py
#define JOIN_WALL_RADIUS 1.6
#define JOIN_CORNER_RADIUS 1.4
#endif

// value of one level channel of a contact map. rect: xy = world xMin, zMin, z = size in metres
float Join_ContactAt(TEXTURE2D_PARAM(map, smp), float2 xz, float3 rect, float4 channel)
{
    return dot(SAMPLE_TEXTURE2D_LOD(map, smp, (xz - rect.xy) / rect.z, 0), channel);
}

// z          height of the pixel above the floor (m)
// cornerNear corner map at p.xz + n.xz * 0.12; 0 = no corner or no map
// footScale  1; bigger = lower damp zone (2.2 for a low wall)
// worn       crumbled-stone picture, q / (8, 4); alpha = where it starts. wornAmount 0 = no picture
// wornTint   colour multiplier of the wall times its large tone factor
// returns the weight of the crumbled stone (use it to blend the crumbled normal map)
float Join_WallFoot(float3 p, float3 n, float z, float cornerNear, float2 q, float footScale,
                    float4 worn, float wornAmount, float3 wornTint, inout float3 colour, out float damp)
{
    bool alongX = abs(n.z) > abs(n.x);
    float plane0 = floor((alongX ? p.z : p.x) / JOIN_CELL + JOIN_CELL_SHIFT);
    float2 q2 = q + float2(plane0 * 7.31, 0);                      // opposite walls do not show the same pattern
    float n0 = JoinSpread(JoinNoise(q2, 41.0).r), n1 = JoinSpread(JoinNoise(q2, 9.0).r);
    float n2 = JoinSpread(JoinNoise(q2, 12.0).g), n3 = JoinSpread(JoinNoise(q2, 3.1).g);
    float dc = cornerNear <= 0.004 ? 9.0 : (1.0 - cornerNear) * JOIN_CORNER_RADIUS;
    float present = smoothstep(-1.5, 0.6, n0) * 0.45 + 0.55;
    float foot = (z * (1.0 - 0.16 * n1) - 0.10 * n2 - 0.10 * max(n1, 0.0) - 0.04 * n3 + (1.0 - present) * 0.6) * footScale;
    float edge = (dc + 0.07 * n2 + 0.06 * n1 + 0.03 * n3) * (1.0 + 0.10 * z);
    float d = min(foot, edge);                                      // irregular distance to the foot or to the corner
    damp = 1.0 - smoothstep(0.05, 1.25, d);
    float crumble = 1.0 - smoothstep(0.0, 0.90, d + 0.18 * n1);
    float k = smoothstep(0.0, 0.30, crumble * 1.35 + 0.55 * worn.a + 0.18 * n2 - 0.60) * wornAmount;
    colour = lerp(colour, worn.rgb * wornTint * 1.05, k);
    colour *= 1.0 - damp * float3(0.66, 0.61, 0.59);
    float sx = (d - 0.90 - 0.05 * n3) / 0.045;                    // no pow(): a negative base gives NaN and white glare
    float salt = exp(-sx * sx) * smoothstep(0.2, 1.4, n2 + 0.5 * n1) * 0.22;
    colour = lerp(colour, float3(0.10, 0.09, 0.075), salt);         // pale line where the damp stops
    float soil = smoothstep(-0.03, 0.09, -(z - 0.07 - 0.05 * n1 - 0.045 * n2 - 0.02 * n3)) * 0.75;
    colour = lerp(colour, float3(0.044, 0.032, 0.020) * (1.0 + 0.2 * n3), soil);
    colour *= 1.0 - 0.42 * exp(-max(d, 0.0) / 0.10);
    return k;
}

// SIMPLEST USE: no maps, no worn picture. Only the floor height and the noise. Damp band and soil, no corners.
void Join_WallFootSimple(float3 p, float3 n, float floorY, float2 q, inout float3 colour, out float damp)
{
    Join_WallFoot(p, n, p.y - floorY, 0.0, q, 1.0, float4(0, 0, 0, 0), 0.0, float3(0, 0, 0), colour, damp);
}

// FLOOR: grit along walls and in corners. Needs the contact maps.
// wallNear, cornerNear: both maps at p.xz. grit: grit picture at p.xz / 2. Returns the weight for the grit normal.
float Join_FloorContact(float3 p, float wallNear, float cornerNear, float3 grit, inout float3 colour)
{
    float2 q = p.xz;
    float n0 = JoinSpread(JoinNoise(q, 41.0).r), n1 = JoinSpread(JoinNoise(q, 9.0).r);
    float n2 = JoinSpread(JoinNoise(q, 12.0).g), n3 = JoinSpread(JoinNoise(q, 3.1).g);
    float d = (1.0 - wallNear) * JOIN_WALL_RADIUS;
    float e = d - 0.17 * n1 - 0.12 * n2 - 0.04 * n3 - 0.10 * n0 - 0.70 * cornerNear;
    float k = (1.0 - smoothstep(0.10, 0.42, e)) * 0.95;
    colour = lerp(colour, grit * float3(0.55, 0.53, 0.47), k);
    colour *= 1.0 - 0.55 * exp(-max(d + 0.03 * n2, 0.0) / 0.10);
    colour *= 1.0 - 0.30 * (1.0 - smoothstep(0.2, 1.1, e));
    return k;
}
#endif
