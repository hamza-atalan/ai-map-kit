// Shared noise for wall_foot, stains and moss. URP: include Core.hlsl first.
// _JoinNoise: tiling value noise, linear (not sRGB), repeat, mip maps. Make it with scripts/noise_map.py.
// The thresholds in the other files expect exactly that spread: another noise gives another look.
#ifndef JOIN_NOISE_INCLUDED
#define JOIN_NOISE_INCLUDED

TEXTURE2D(_JoinNoise); SAMPLER(sampler_JoinNoise);

// q = metres on the surface plane, period = metres of one tile of the picture
float4 JoinNoise(float2 q, float period) { return SAMPLE_TEXTURE2D(_JoinNoise, sampler_JoinNoise, q / period); }
// stretches noise around 0.5 to about -2..2
float JoinSpread(float x) { return clamp((x - 0.5) * 7.0, -2.0, 2.0); }
#endif
