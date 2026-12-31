// Ready example that connects the include files of this folder to URP. Textures and room sizes come from JoinMaps.cs.
Shader "Set/StoneRoom"
{
    // _Mode: 0 wall, 1 floor, 2 loose stone (triplanar), 3 wood, 4 ceiling, 5 clay, 6 iron
    Properties
    {
        _MainTex ("Picture", 2D) = "white" {}
        _Bump ("Normal", 2D) = "bump" {}
        _Tint ("Tint", Color) = (1,1,1,1)
        _Mode ("Mode", Float) = 0
        _BumpK ("Normal strength", Float) = 1
        _FloorTiles ("Floor: stones per UV unit", Float) = 4
        _MossUpTo ("Loose stone: moss below this height (m)", Float) = 1.4
    }
    SubShader
    {
        Tags { "RenderType"="Opaque" "RenderPipeline"="UniversalPipeline" }
        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma target 4.5
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile _ _ADDITIONAL_LIGHTS
            #pragma multi_compile_fragment _ _ADDITIONAL_LIGHT_SHADOWS
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #pragma multi_compile _ _CLUSTER_LIGHT_LOOP
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "join_noise.hlsl"
            #include "wall_foot.hlsl"
            #include "stains.hlsl"
            #include "moss.hlsl"
            #include "rust.hlsl"

            CBUFFER_START(UnityPerMaterial)
            float4 _MainTex_ST; float4 _Tint; float _Mode; float _BumpK; float _FloorTiles; float _MossUpTo;
            CBUFFER_END
            TEXTURE2D(_MainTex); SAMPLER(sampler_MainTex);
            TEXTURE2D(_Bump); SAMPLER(sampler_Bump);
            TEXTURE2D(_ContactWall); TEXTURE2D(_ContactCorner); SAMPLER(sampler_linear_clamp);
            TEXTURE2D(_StainWall); TEXTURE2D(_StainFloor); TEXTURE2D(_MossWallMap); TEXTURE2D(_MossFloorMap);
            SAMPLER(sampler_linear_repeat); SAMPLER(sampler_linear_mirror); SAMPLER(sampler_trilinear_repeat);
            TEXTURE2D(_Grit); TEXTURE2D(_GritN); TEXTURE2D(_Worn); TEXTURE2D(_WornN); TEXTURE2D(_Rock); TEXTURE2D(_RustTex);
            // set by JoinMaps.cs
            float4 _RoomAmbient;
            float4 _AreaRect;     // xy = xMin, zMin; z = side of the square the contact maps and floor stains cover (m)
            float4 _RoomRect;     // xMin, zMin, xMax, zMax of the walkable floor (moss in joints)
            float4 _WallSpan;     // xy = metres covered by the wall stain and moss pictures (width, height); z = floor height
            float4 _WornSize;     // xy = metres covered by the crumbled stone picture

            struct A { float4 v : POSITION; float3 n : NORMAL; float2 uv : TEXCOORD0; };
            struct V { float4 cs : SV_POSITION; float3 ws : TEXCOORD0; float3 n : TEXCOORD1; float2 uv : TEXCOORD2; };
            V vert(A i)
            {
                V o; o.ws = TransformObjectToWorld(i.v.xyz); o.cs = TransformWorldToHClip(o.ws);
                o.n = TransformObjectToWorldNormal(i.n); o.uv = i.uv; return o;
            }

            // tangent normal to world, with a frame built from screen derivatives
            float3 Perturb(float3 n, float3 p, float2 uv, float3 tn)
            {
                float3 dp1 = ddx(p), dp2 = ddy(p); float2 du1 = ddx(uv), du2 = ddy(uv);
                float3 c2 = cross(dp2, n), c1 = cross(n, dp1);
                float3 t = c2 * du1.x + c1 * du2.x, b = c2 * du1.y + c1 * du2.y;
                float m = max(dot(t,t), dot(b,b));
                if (m < 1e-20) return n;
                float k = rsqrt(m);
                return normalize(t * k * tn.x + b * k * tn.y + n * tn.z);
            }

            float3 Tri(TEXTURE2D_PARAM(tex, smp), float3 p, float3 n, float tile)
            {
                float3 w = pow(abs(n), 4); w /= (w.x + w.y + w.z);
                return SAMPLE_TEXTURE2D(tex, smp, p.zy / tile).rgb * w.x + SAMPLE_TEXTURE2D(tex, smp, p.xz / tile + 0.37).rgb * w.y
                     + SAMPLE_TEXTURE2D(tex, smp, p.xy / tile + 0.71).rgb * w.z;
            }

            half4 frag(V i) : SV_Target
            {
                float3 p = i.ws; float3 gn = normalize(i.n); float3 n = gn;
                float3 col = 0; float smooth = 0.12, metal = 0, ao = 1; float3 emis = 0;
                int mode = (int)(_Mode + 0.5);
                bool alongX = abs(gn.z) > abs(gn.x);
                float2 q = alongX ? p.xy : p.zy;
                float up = p.y - _WallSpan.z;                       // height above the floor
                if (abs(gn.y) > 0.6) q = p.xz;
                float4 noiseBig = JoinNoise(q, 22.857);
                float macro = Join_Macro(noiseBig.r);

                if (mode == 0)
                {
                    float3 base = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv).rgb * _Tint.rgb;
                    float grey = dot(base, float3(0.3, 0.59, 0.11));
                    float3 tn = UnpackNormal(SAMPLE_TEXTURE2D(_Bump, sampler_Bump, i.uv)); tn.xy *= _BumpK;
                    n = Perturb(gn, p, i.uv, normalize(tn));
                    col = base * macro;
                    float damp = 0;
                    if (gn.y < 0.6)
                    {
                        float corner = Join_ContactAt(TEXTURE2D_ARGS(_ContactCorner, sampler_linear_clamp), p.xz + gn.xz * 0.12, _AreaRect.xyz, float4(1,0,0,0));
                        float4 worn = SAMPLE_TEXTURE2D(_Worn, sampler_trilinear_repeat, q / _WornSize.xy);
                        float k = Join_WallFoot(p, gn, up, corner, q, 1.35, worn, 0.6, _Tint.rgb * macro, col, damp);
                        float3 wn = UnpackNormal(SAMPLE_TEXTURE2D(_WornN, sampler_trilinear_repeat, q / _WornSize.xy));
                        n = normalize(lerp(n, Perturb(gn, p, q / _WornSize.xy, wn), k * 0.35));
                    }
                    float2 gx, gy;
                    float2 wuv = Join_WallUv(p, gn, ddx(p), ddy(p), _WallSpan.xy, _WallSpan.z, 2.0, 0.7, gx, gy);
                    col *= Join_StainFactor(SAMPLE_TEXTURE2D_GRAD(_StainWall, sampler_linear_repeat, wuv, gx, gy).r, 1.5);
                    float map = SAMPLE_TEXTURE2D_GRAD(_MossWallMap, sampler_linear_repeat, wuv, gx, gy).r;
                    float moss = Join_MossWall(map, grey, damp, q);
                    if (gn.y >= 0.6) moss = saturate(Join_MossUp(noiseBig.g, gn));
                    moss = Join_ApplyMoss(moss, 0.85, 1.0, float3(0.075, 0.115, 0.024), q, col);
                    smooth = lerp(0.1, 0.02, moss);
                }
                else if (mode == 1)
                {
                    float2 bukme = (float2(JoinNoise(p.xz, 11.0).g, JoinNoise(p.xz + 3.7, 11.0).g) - 0.5) * 0.11
                                 + (float2(JoinNoise(p.xz, 4.1).b, JoinNoise(p.xz + 1.9, 4.1).b) - 0.5) * 0.035;
                    i.uv += bukme;
                    float2 tas = floor(i.uv * _FloorTiles);
                    float ton = 0.72 + 0.5 * frac(tas.x * 0.618034 + tas.y * 0.754878);
                    float3 raw = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv).rgb;
                    float grey = dot(raw, float3(0.3, 0.59, 0.11));
                    float3 tn = UnpackNormal(SAMPLE_TEXTURE2D(_Bump, sampler_Bump, i.uv)); tn.xy *= _BumpK;
                    n = Perturb(gn, p, i.uv, normalize(tn));
                    col = raw * _Tint.rgb * macro * ton;
                    float2 gx, gy;
                    float2 fuv = Join_FloorUv(p, ddx(p), ddy(p), _AreaRect.xy, _AreaRect.z, gx, gy);
                    col *= Join_StainFactor(SAMPLE_TEXTURE2D_GRAD(_StainFloor, sampler_linear_repeat, fuv, gx, gy).r, 1.4);
                    // dust and soil patches: hide the straight grid of the paving here and there
                    float dirt = smoothstep(0.43, 0.62, JoinNoise(p.xz, 17.0).r * 0.6 + JoinNoise(p.xz, 5.3).g * 0.4);
                    col = lerp(col, float3(0.050, 0.038, 0.024) * (0.7 + 0.8 * JoinNoise(p.xz, 3.1).b), dirt * 0.75);
                    n = normalize(lerp(n, gn, dirt * 0.6));
                    float wn = Join_ContactAt(TEXTURE2D_ARGS(_ContactWall, sampler_linear_clamp), p.xz, _AreaRect.xyz, float4(1,0,0,0));
                    float cn = Join_ContactAt(TEXTURE2D_ARGS(_ContactCorner, sampler_linear_clamp), p.xz, _AreaRect.xyz, float4(1,0,0,0));
                    float3 grit = SAMPLE_TEXTURE2D(_Grit, sampler_trilinear_repeat, p.xz / 2).rgb;
                    float k = Join_FloorContact(p, wn, cn, grit, col);
                    float3 gnm = UnpackNormal(SAMPLE_TEXTURE2D(_GritN, sampler_trilinear_repeat, p.xz / 2));
                    n = normalize(lerp(n, Perturb(gn, p, p.xz / 2, gnm), k));
                    float map = SAMPLE_TEXTURE2D_GRAD(_MossFloorMap, sampler_linear_repeat, fuv, gx, gy).r;
                    float joint = Join_JointFromGrey(grey, float2(0.022, 0.045));
                    float moss = Join_MossJoints(p, p.xz, joint * smoothstep(0.35, 0.75, wn), map, _RoomRect);
                    moss = Join_ApplyMoss(moss, 0.75, 1.0, float3(0.075, 0.112, 0.026), p.xz, col);
                    smooth = lerp(0.16, 0.03, max(moss, k));
                }
                else if (mode == 2)
                {
                    col = Tri(TEXTURE2D_ARGS(_Rock, sampler_linear_mirror), p, gn, 0.9) * _Tint.rgb * macro;
                    col *= 0.8 + 0.4 * JoinNoise(q, 4.0).g;
                    col *= lerp(0.55, 1.0, smoothstep(0.0, 0.3, up));
                    float dust = smoothstep(0.5, 0.95, gn.y) * JoinNoise(p.xz, 3.0).b;
                    col = lerp(col, float3(0.07, 0.058, 0.042), dust * 0.55);
                    Join_ApplyMoss(Join_MossUp(noiseBig.g, gn) * smoothstep(_MossUpTo, 0.0, up), 0.6, 1.0, float3(0.075, 0.115, 0.024), q, col);
                    smooth = 0.06;
                }
                else if (mode == 3)
                {
                    col = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv).rgb * _Tint.rgb;
                    col *= 0.75 + 0.5 * JoinNoise(q, 9.0).r;
                    col = lerp(col, float3(0.07, 0.06, 0.045), smoothstep(0.6, 1.0, gn.y) * JoinNoise(p.xz, 4.0).b * 0.5);
                }
                else if (mode == 4)
                {
                    col = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, i.uv).rgb * _Tint.rgb * macro;
                    float2 gx, gy;
                    float2 fuv = Join_FloorUv(p, ddx(p), ddy(p), _AreaRect.xy, _AreaRect.z, gx, gy);
                    col *= Join_StainFactor(SAMPLE_TEXTURE2D_GRAD(_StainFloor, sampler_linear_repeat, fuv.yx + 0.43, gx.yx, gy.yx).r, 1.3);
                    Join_ApplyMoss(smoothstep(0.55, 0.7, JoinNoise(p.xz, 9.0).r), 0.5, 1.0, float3(0.05, 0.08, 0.02), p.xz, col);
                }
                else if (mode == 5)
                {
                    col = _Tint.rgb * (0.6 + 0.8 * JoinNoise(q + p.y, 1.3).b) * (0.8 + 0.4 * JoinNoise(q, 7.0).g);
                    col = lerp(col, float3(0.03, 0.035, 0.015), smoothstep(0.14, 0.0, up));
                }
                else
                {
                    float3 r = Tri(TEXTURE2D_ARGS(_RustTex, sampler_linear_repeat), p, gn, 1.0);
                    float place = JoinNoise(p.xz + p.y, 9.0).r; float k;
                    Join_Rust(r, saturate((place - 0.3) / 0.4), gn.y, col, metal, smooth, k);
                }

                InputData d = (InputData)0;
                d.positionWS = p; d.positionCS = i.cs; d.normalWS = n;
                d.viewDirectionWS = GetWorldSpaceNormalizeViewDir(p);
                d.normalizedScreenSpaceUV = GetNormalizedScreenSpaceUV(i.cs);
                d.bakedGI = _RoomAmbient.rgb * (0.75 + 0.25 * n.y);
                d.shadowMask = 1;
                SurfaceData s = (SurfaceData)0;
                s.albedo = col; s.metallic = metal; s.smoothness = smooth; s.occlusion = ao; s.alpha = 1; s.emission = emis;
                s.normalTS = float3(0,0,1);
                return UniversalFragmentPBR(d, s);
            }
            ENDHLSL
        }
        UsePass "Universal Render Pipeline/Lit/ShadowCaster"
        UsePass "Universal Render Pipeline/Lit/DepthOnly"
    }
}
