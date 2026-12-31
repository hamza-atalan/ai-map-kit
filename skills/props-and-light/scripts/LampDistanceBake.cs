// Distance maps of the lamps: from every lamp 128 x 128 rays (octahedral) against what is drawn as stone. The result is
// one half-float atlas and a small grid that tells lamp_shadow.hlsl which lamp stands where. Put in an Editor folder.
// Bake again after a lamp, door or wall changed. Uses a temporary layer (31) that must be free.
using System;
using System.Collections.Generic;
using System.Linq;
using Unity.Collections;
using Unity.Jobs;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Experimental.Rendering;

public static class LampDistanceBake
{
    const int Inner = 128, Border = 3, Tile = Inner + 2 * Border, PerRow = 12, TempLayer = 31;
    const float Cell = 1.0f;       // two lamps in one cell stop the bake

    static Vector3 Decode(float u, float v)
    {
        if (u < 0f) { u = -u; v = 1f - v; }
        if (u > 1f) { u = 2f - u; v = 1f - v; }
        if (v < 0f) { v = -v; u = 1f - u; }
        if (v > 1f) { v = 2f - v; u = 1f - u; }
        float x = u * 2f - 1f, z = v * 2f - 1f, y = 1f - Mathf.Abs(x) - Mathf.Abs(z);
        if (y < 0f)
        {
            float ox = x;
            x = (1f - Mathf.Abs(z)) * (ox >= 0f ? 1f : -1f);
            z = (1f - Mathf.Abs(ox)) * (z >= 0f ? 1f : -1f);
        }
        return new Vector3(x, y, z).normalized;
    }

    public static string Fingerprint(IEnumerable<Light> lamps)
    {
        unchecked
        {
            int h = 17;
            foreach (var l in lamps)
            {
                var p = Vector3Int.RoundToInt(l.transform.position * 100f);
                h = ((h * 31 + p.x) * 31 + p.y) * 31 + p.z;
                h = h * 31 + Mathf.RoundToInt(l.range * 10f);
            }
            return h.ToString("X8");
        }
    }

    /// <summary>lamps: point lights. stone: the drawn meshes that stop light (leave out bars, rubble, single stones).
    /// The paths are asset paths (.asset); target gets the result.</summary>
    public static string Bake(Light[] lamps, MeshFilter[] stone, string atlasPath, string idsPath, LampShadowData target)
    {
        lamps = lamps.Where(l => l.type == LightType.Point && l.enabled).OrderBy(l => l.transform.parent ? l.transform.parent.name : l.name, StringComparer.Ordinal).ToArray();
        if (lamps.Length == 0 || lamps.Length > 250) throw new InvalidOperationException(lamps.Length + " lamps");

        // grid of ids: one lamp per cell, else stop
        var min = lamps[0].transform.position; var max = min;
        foreach (var l in lamps) { min = Vector3.Min(min, l.transform.position); max = Vector3.Max(max, l.transform.position); }
        min -= Vector3.one * (Cell * 1.37f); max += Vector3.one * (Cell * 1.37f);
        var dim = Vector3Int.CeilToInt((max - min) / Cell);
        var grid = new byte[dim.x * dim.y * dim.z];
        for (int i = 0; i < lamps.Length; i++)
        {
            var c = Vector3Int.FloorToInt((lamps[i].transform.position - min) / Cell);
            int k = c.x + dim.x * (c.y + dim.y * c.z);
            if (grid[k] != 0) throw new InvalidOperationException($"{lamps[i].name} and {lamps[grid[k] - 1].name} share a cell of {Cell} m");
            grid[k] = (byte)(i + 1);
        }

        var temps = new List<GameObject>();
        int rows = (lamps.Length + PerRow - 1) / PerRow, width = PerRow * Tile, height = rows * Tile;
        var data = new NativeArray<ushort>(width * height, Allocator.Persistent);
        for (int i = 0; i < data.Length; i++) data[i] = Mathf.FloatToHalf(1000f);
        int tris = 0; var inStone = new List<string>();
        bool backfaces = Physics.queriesHitBackfaces;
        try
        {
            foreach (var f in stone)
            {
                var r = f.GetComponent<MeshRenderer>();
                if (r == null || !r.enabled || f.sharedMesh == null) continue;
                var go = new GameObject("TempLampBake") { hideFlags = HideFlags.HideAndDontSave, layer = TempLayer };
                temps.Add(go);
                go.transform.SetPositionAndRotation(f.transform.position, f.transform.rotation);
                go.transform.localScale = f.transform.lossyScale;
                go.AddComponent<MeshCollider>().sharedMesh = f.sharedMesh;
                for (int s = 0; s < f.sharedMesh.subMeshCount; s++) tris += (int)f.sharedMesh.GetIndexCount(s) / 3;
            }
            Physics.SyncTransforms();
            var query = new QueryParameters(1 << TempLayer, false, QueryTriggerInteraction.Ignore, true);     // back faces too: a lamp in a wall is found
            var commands = new NativeArray<RaycastCommand>(Tile * Tile, Allocator.Persistent);
            var hits = new NativeArray<RaycastHit>(Tile * Tile, Allocator.Persistent);
            try
            {
                for (int i = 0; i < lamps.Length; i++)
                {
                    var p = lamps[i].transform.position; float reach = lamps[i].range + 1f;
                    for (int y = 0; y < Tile; y++)
                        for (int x = 0; x < Tile; x++)
                            commands[y * Tile + x] = new RaycastCommand(p, Decode((x + 0.5f - Border) / Inner, (y + 0.5f - Border) / Inner), query, reach);
                    RaycastCommand.ScheduleBatch(commands, hits, 256).Complete();
                    int cx = i % PerRow * Tile, cy = i / PerRow * Tile, back = 0;
                    for (int y = 0; y < Tile; y++)
                        for (int x = 0; x < Tile; x++)
                        {
                            var h = hits[y * Tile + x];
                            bool hit = h.colliderEntityId != EntityId.None;
                            if (hit && Vector3.Dot(h.normal, commands[y * Tile + x].direction) > 0f) back++;
                            data[(cy + y) * width + cx + x] = Mathf.FloatToHalf(hit ? h.distance : 1000f);
                        }
                    if (back > Tile * Tile / 2) inStone.Add(lamps[i].name);
                }
            }
            finally { commands.Dispose(); hits.Dispose(); }

            var atlas = new Texture2D(width, height, GraphicsFormat.R16_SFloat, TextureCreationFlags.None)
            { name = "LampAtlas", filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp };
            atlas.SetPixelData(data, 0); atlas.Apply(false, false);
            var ids = new Texture3D(dim.x, dim.y, dim.z, GraphicsFormat.R8_UNorm, TextureCreationFlags.None)
            { name = "LampIds", filterMode = FilterMode.Point, wrapMode = TextureWrapMode.Clamp };
            ids.SetPixelData(grid, 0); ids.Apply(false, false);
            atlas = Keep(atlas, atlasPath); ids = Keep(ids, idsPath);

            var c = target;
            Undo.RecordObject(c, "Bake lamp shadows");
            c.atlas = atlas; c.ids = ids;
            c.gridMin = new Vector4(min.x, min.y, min.z, 1f / Cell);
            c.gridDim = new Vector4(dim.x, dim.y, dim.z, 0f);
            c.tile = new Vector4(Tile, PerRow, 1f / width, 1f / height);
            c.fingerprint = Fingerprint(lamps);
            EditorUtility.SetDirty(c);
            c.Apply();
            EditorSceneManager.MarkSceneDirty(c.gameObject.scene);
        }
        finally
        {
            foreach (var t in temps) UnityEngine.Object.DestroyImmediate(t);
            data.Dispose();
            Physics.queriesHitBackfaces = backfaces;
        }
        return $"{lamps.Length} lamps, {temps.Count} meshes ({tris} tris), atlas {width} x {height}, grid {dim}; lamps in stone: {(inStone.Count == 0 ? "none" : string.Join(", ", inStone))}";
    }

    // same asset, same GUID when baked again
    static T Keep<T>(T fresh, string path) where T : UnityEngine.Object
    {
        var old = AssetDatabase.LoadAssetAtPath<T>(path);
        if (old == null) { AssetDatabase.CreateAsset(fresh, path); return fresh; }
        EditorUtility.CopySerialized(fresh, old);
        UnityEngine.Object.DestroyImmediate(fresh);
        EditorUtility.SetDirty(old);
        AssetDatabase.SaveAssetIfDirty(old);
        return old;
    }
}
