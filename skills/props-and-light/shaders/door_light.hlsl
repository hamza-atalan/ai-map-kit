// Soft light through doorways without extra lights. A lamp of the next room still lights a pixel if the straight line
// from the pixel to the lamp goes through the doorway; the edge gets soft with distance.
// Data formats, usage and settings: references/doorway-light.md. URP: include after Lighting.hlsl.
#ifndef LIGHT_DOOR_INCLUDED
#define LIGHT_DOOR_INCLUDED

TEXTURE2D(_ZoneMap);              // linear, point, clamp, no mip maps, uncompressed RGBA32, (cells.x * levels) x cells.y
TEXTURE2D_FLOAT(_DoorTable);      // RGBAFloat, 3 x doors, point, no mip maps

float _DoorLight;                 // 1 = on, 0 = layers of the mesh only
float4 _MapOrigin;                // xyz: place of the map's zero in the world
float4 _ZoneGrid;                 // xy = world x, z of cell (0, 0) in map space; zw = cells per level in x, z (1 m each)
float4 _ZoneLevels;               // x = top floor height, y = level height, z = level count, w = height above which no zones
uint _RoomLayerBits;              // rendering layers that mean "rooms" (source: 30 = bits 1-4)

struct DoorZone { uint mask; uint hall; int3 door; };

int Light_Level(float3 p) { return clamp((int)floor((_ZoneLevels.x - p.y - 0.02) / _ZoneLevels.y) + 1, 0, (int)_ZoneLevels.z - 1); }

uint4 Light_Cell(float3 p)
{
    int2 cell = (int2)floor(p.xz - _ZoneGrid.xy);
    if (any(cell < 0) || cell.x >= (int)_ZoneGrid.z || cell.y >= (int)_ZoneGrid.w) return 0;
    return (uint4)round(LOAD_TEXTURE2D(_ZoneMap, int2(Light_Level(p) * (int)_ZoneGrid.z + cell.x, cell.y)) * 255.0);
}

// once per pixel. p is in map space = world - _MapOrigin.xyz
DoorZone Light_GetZone(float3 positionWS, float3 geometricNormal, uint meshMask)
{
    DoorZone o; o.mask = meshMask; o.hall = 0; o.door = 0;
    if (_DoorLight < 0.5) return o;
    float3 p = positionWS - _MapOrigin.xyz + geometricNormal * 0.15;          // the air in front of the surface
    if (p.y > _ZoneLevels.w) return o;
    uint4 z = Light_Cell(p);
    if (z.r > 0) { o.mask = z.r & _RoomLayerBits; o.hall = z.r >> 5; }
    o.door = (int3)z.gba;
    return o;
}

float Light_Rect(float3 p, float3 d, float axis, float plane, float4 rect, out bool crosses)
{
    float a = axis < 0.5 ? p.x : p.z, da = axis < 0.5 ? d.x : d.z;
    float t = abs(da) > 1e-5 ? (plane - a) / da : -1.0;
    crosses = t > 1e-4 && t < 1.0;
    if (!crosses) return 1.0;
    float3 q = p + d * t;
    float side = axis < 0.5 ? q.z : q.x;
    float s = 1.1 * t + 0.012;                                           // half shadow: 0 at the doorway, wider behind it
    float2 out2 = float2(max(rect.x - side, side - rect.y), max(rect.z - q.y, q.y - rect.w));
    float2 w = 1.0 - smoothstep(0.0, 1.0, out2 / (2.0 * s));
    return w.x * w.y;
}

// 1 = this lamp lights the pixel fully, 0 = not at all. lampPos and p in map space. Needs _DoorLight = 1.
float Light_DoorWeight(DoorZone zone, uint lampMask, float3 lampPos, float3 p)
{
    // a hall that is one shaft over two floors: a lamp of the floor above or below with the same layer must not reach it
    if (zone.hall > 0) { if ((Light_Cell(lampPos).r >> 5) == zone.hall) return 1.0; if ((lampMask & _RoomLayerBits) == _RoomLayerBits) return 1.0; }
    else if (lampMask & zone.mask) return 1.0;
    float w = 0.0;
    float3 d = lampPos - p;
    [unroll] for (int i = 0; i < 3; i++)
    {
        int n = zone.door[i];
        if (n == 0) break;
        float4 a = LOAD_TEXTURE2D(_DoorTable, int2(0, n - 1)), b = LOAD_TEXTURE2D(_DoorTable, int2(1, n - 1)), c = LOAD_TEXTURE2D(_DoorTable, int2(2, n - 1));
        float lampSide = (a.x < 0.5 ? lampPos.x : lampPos.z) - a.y;
        uint there = (uint)round(lampSide > 0.0 ? c.y : c.x);
        if (!(lampMask & there)) continue;
        bool crosses, unused;
        float w0 = Light_Rect(p, d, a.x, a.y, b, crosses);
        if (!crosses) continue;
        w = max(w, min(w0, Light_Rect(p, d, a.x, a.z, b, unused)));
    }
    return w;
}
#endif
