// Gives lamp_shadow.hlsl its baked data. Put in any runtime folder; filled by LampDistanceBake.
using UnityEngine;

[ExecuteAlways, DisallowMultipleComponent]
public class LampShadowData : MonoBehaviour
{
    public Texture2D atlas;
    public Texture3D ids;
    public Vector4 gridMin, tile, gridDim;
    [Tooltip("Places and ranges the bake was made for")] public string fingerprint;

    static readonly int Atlas = Shader.PropertyToID("_LampAtlas"), Ids = Shader.PropertyToID("_LampId"),
        Min = Shader.PropertyToID("_LampMin"), Tile = Shader.PropertyToID("_LampTile"), Dim = Shader.PropertyToID("_LampDim"),
        On = Shader.PropertyToID("_LampOn");

    void OnEnable() => Apply();
    void OnValidate() { if (isActiveAndEnabled) Apply(); }
    void OnDisable() => Shader.SetGlobalFloat(On, 0f);

    public void Apply()
    {
        if (atlas == null || ids == null) { Shader.SetGlobalFloat(On, 0f); return; }
        Shader.SetGlobalTexture(Atlas, atlas);
        Shader.SetGlobalTexture(Ids, ids);
        Shader.SetGlobalVector(Min, gridMin);
        Shader.SetGlobalVector(Tile, tile);
        Shader.SetGlobalVector(Dim, gridDim);
        Shader.SetGlobalFloat(On, 1f);
    }
}
