// Moss and wet patches. Settings: references/moss.md
// Pick ONE reach function for a material, then Join_ApplyMoss.
#ifndef JOIN_MOSS_INCLUDED
#define JOIN_MOSS_INCLUDED

#include "join_noise.hlsl"

// no map needed: patches plus upward faces (loose stones, parapets). noiseG = JoinNoise(q, 22.857).g
float Join_MossUp(float noiseG, float3 n) { return noiseG * 2.4 - 1.75 + saturate((n.y - 0.2) / 0.75); }

// joints from a mask picture of the stone (R = joint)
float Join_MossMask(float joint, float2 q) { return joint * 1.5 + JoinNoise(q, 23.333).a * 5.0 - 2.85 - 0.55; }

// walls: map = where water runs (not tiled). grey = luminance of the stone picture, damp = from wall_foot (or 0)
float Join_MossWall(float map, float grey, float damp, float2 q)
{
    float reach = map + (JoinNoise(q, 5.7).g - 0.5) * 0.55 + (0.16 - grey) * 1.6;
    reach *= 1.0 - 0.35 * damp;
    return smoothstep(0.22, 1.0, reach) * 0.92;
}

// joint of a stone floor picture: from its alpha, or from dark grey (range.x = full, range.y = none)
float Join_JointFromGrey(float grey, float2 range) { return 1.0 - smoothstep(range.x, range.y, grey); }

// floors: moss in joints inside a rectangle, plus patches from a floor map
// box = xMin, zMin, xMax, zMax of the joint moss
float Join_MossJoints(float3 p, float2 q, float joint, float map, float4 box)
{
    float inside = min(min(p.x - box.x, box.z - p.x), min(p.z - box.y, box.w - p.z));
    float jointMoss = saturate(joint * 1.5 + JoinNoise(q, 23.333).a * 5.0 - 2.85 - 0.55) * saturate(inside / 3.0);
    float reach = map + (JoinNoise(q, 5.7).g - 0.5) * 0.55 + joint * 0.30;
    return max(jointMoss, smoothstep(0.22, 1.0, reach) * 0.92);
}

// colours the albedo; returns the final moss weight. area = 1, or 0..1 to keep moss to one part of the map
float Join_ApplyMoss(float moss, float amount, float area, float3 lightEnd, float2 q, inout float3 colour)
{
    moss = saturate(moss) * amount * area;
    float3 mossColour = lerp(float3(0.018, 0.032, 0.008), lightEnd, JoinNoise(q, 2.2857).b);
    colour = lerp(colour, mossColour, moss);
    return moss;
}

// wet floor: smooth patches. area as above
float Join_WetSmoothness(float dry, float2 q, float area)
{
    return lerp(dry, 0.94, smoothstep(0.50, 0.58, JoinNoise(q, 38.182).a) * area);
}
#endif
