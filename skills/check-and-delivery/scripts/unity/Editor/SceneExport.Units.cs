using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using Unity.Collections;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using Object = UnityEngine.Object;

namespace MapTools.Editor
{
    // The units of work: each writes one object, mesh, texture or file block.
    public static partial class SceneExport
    {
        const int TreeBlock = 2000, HashBlock = 4 << 20;
        static readonly string[] Lists = { "objects.jsonl", "lodgroups.jsonl", "meshes.jsonl", "materials.jsonl", "textures.jsonl", "lights.jsonl", "markers.jsonl", "trees.jsonl" };
        static readonly string[] Pictures = { ".png", ".jpg", ".jpeg", ".tga", ".tif", ".tiff", ".psd", ".exr" };

        static IncrementalHash hash;
        static int hashFile;
        static long hashAt;

        static int Count(Phase phase)
        {
            switch (phase)
            {
                case Phase.Objects: return plan.entries.Count;
                case Phase.Lods: return plan.lods.Count;
                case Phase.Meshes: return plan.meshes.Count;
                case Phase.Materials: return plan.materials.Count;
                case Phase.Textures: return plan.textures.Count;
                case Phase.Lights: return plan.lights.Count;
                case Phase.Markers: return 1;
                case Phase.Terrain: return plan.terrain == null ? 1 : 4;
                case Phase.Trees: return plan.terrain == null ? 0 : (plan.terrain.terrainData.treeInstanceCount + TreeBlock - 1) / TreeBlock;
                case Phase.Hash: return Math.Max(st.hashes.Count + 1, st.files.Count);
                case Phase.Manifest: return 1;
                default: return 0;
            }
        }

        static void Unit(Phase phase, int i)
        {
            switch (phase)
            {
                case Phase.Objects: ObjectLine(i); break;
                case Phase.Lods: LodLine(plan.lods[i]); break;
                case Phase.Meshes: MeshBlock(plan.meshes[i]); break;
                case Phase.Materials: MaterialLine(plan.materials[i]); break;
                case Phase.Textures: TextureLine(plan.textures[i]); break;
                case Phase.Lights: LightLine(plan.lights[i]); break;
                case Phase.Markers:
                    foreach (var name in Lists) Append(name, new byte[0]);
                    foreach (var m in plan.markers) Line("markers.jsonl", m);
                    break;
                case Phase.Terrain: TerrainPart(i); break;
                case Phase.Trees: Trees(i); break;
                case Phase.Hash: HashStep(); break;
                case Phase.Manifest: Manifest(); break;
            }
        }

        // ---------------------------------------------------------------- objects

        static string ColliderJson(Collider c)
        {
            var head = ",\"enabled\":" + Flag(c.enabled) + ",\"trigger\":" + Flag(c.isTrigger);
            switch (c)
            {
                case MeshCollider m: return "{\"type\":\"mesh\"" + head + ",\"mesh\":" + Str(plan.Key(m.sharedMesh)) + ",\"convex\":" + Flag(m.convex);
                case BoxCollider b: return "{\"type\":\"box\"" + head + ",\"center\":" + Vec(b.center) + ",\"size\":" + Vec(b.size);
                case SphereCollider s: return "{\"type\":\"sphere\"" + head + ",\"center\":" + Vec(s.center) + ",\"radius\":" + Num(s.radius);
                case CapsuleCollider k: return "{\"type\":\"capsule\"" + head + ",\"center\":" + Vec(k.center) + ",\"radius\":" + Num(k.radius) + ",\"height\":" + Num(k.height) + ",\"direction\":" + k.direction;
                case TerrainCollider _: return "{\"type\":\"terrain\"" + head;
                default: return "{\"type\":\"other\"" + head + ",\"kind\":" + Str(c.GetType().Name);
            }
        }

        static void ObjectLine(int i)
        {
            var e = plan.entries[i];
            var go = e.go;
            var t = go.transform;
            var renderer = "null";
            var colliders = "[]";
            var effect = go.GetComponent<ParticleSystem>() != null;
            if (e.active)
            {
                var r = go.GetComponent<MeshRenderer>();
                var f = go.GetComponent<MeshFilter>();
                if (r != null && f != null && f.sharedMesh != null)
                    renderer = "{\"enabled\":" + Flag(r.enabled) + ",\"mesh\":" + Str(plan.Key(f.sharedMesh))
                        + ",\"materials\":" + List(r.sharedMaterials.Select(m => Str(plan.Key(m))))
                        + ",\"castShadows\":" + Str(r.shadowCastingMode.ToString()) + ",\"bounds\":" + Box(r.bounds) + "}";
                colliders = List(go.GetComponents<Collider>().Select(c => ColliderJson(c) + "}"));
            }
            var prefab = PrefabUtility.GetPrefabAssetPathOfNearestInstanceRoot(go);
            var off = e.active ? "" : ",\"offBy\":" + Str(go.activeSelf ? "parent" : "self");
            Line("objects.jsonl", "{\"id\":" + i + ",\"gid\":" + Str(plan.Gid(go)) + ",\"path\":" + Str(e.path) + ",\"name\":" + Str(go.name)
                + ",\"parent\":" + (t.parent == null ? "null" : Str(plan.Gid(t.parent.gameObject)))
                + ",\"role\":" + Str("own") + ",\"section\":" + Str(e.section) + ",\"active\":" + Flag(e.active) + off
                + ",\"layer\":" + go.layer + ",\"static\":" + (int)GameObjectUtility.GetStaticEditorFlags(go)
                + ",\"pos\":" + Vec(t.position) + ",\"rot\":" + Arr(t.rotation.x, t.rotation.y, t.rotation.z, t.rotation.w)
                + ",\"scale\":" + Vec(t.lossyScale) + ",\"matrix\":" + Matrix(t.localToWorldMatrix)
                + ",\"prefab\":" + (string.IsNullOrEmpty(prefab) ? "null" : Str(prefab))
                + (effect ? ",\"effect\":true" : "") + ",\"renderer\":" + renderer + ",\"colliders\":" + colliders + "}");
        }

        static void LodLine(LODGroup g)
        {
            var levels = g.GetLODs().Select(l => "{\"height\":" + Num(l.screenRelativeTransitionHeight) + ",\"objects\":"
                + List(l.renderers.Where(r => r != null && plan.listed.ContainsKey(r.gameObject)).Select(r => plan.entries.IndexOf(plan.listed[r.gameObject]).ToString())) + "}");
            Line("lodgroups.jsonl", "{\"gid\":" + Str(plan.Gid(g.gameObject)) + ",\"path\":" + Str(PathOf(g.transform)) + ",\"size\":" + Num(g.size)
                + ",\"fade\":" + Str(g.fadeMode.ToString()) + ",\"levels\":" + List(levels) + "}");
        }

        // ---------------------------------------------------------------- meshes

        static byte[] Bytes<T>(NativeArray<T> a) where T : struct => a.Reinterpret<byte>(System.Runtime.InteropServices.Marshal.SizeOf<T>()).ToArray();

        static void MeshBlock(Mesh mesh)
        {
            using (var array = MeshUtility.AcquireReadOnlyMeshData(mesh))
            {
                var d = array[0];
                var n = d.vertexCount;
                var indices = new List<int>();
                var subs = new List<string>();
                for (var s = 0; s < d.subMeshCount; s++)
                {
                    var sub = d.GetSubMesh(s);
                    var count = 0;
                    if (sub.topology == MeshTopology.Triangles)
                    {
                        count = sub.indexCount;
                        using (var x = new NativeArray<int>(count, Allocator.Temp))
                        {
                            d.GetIndices(x, s, true);
                            indices.AddRange(x.ToArray());
                        }
                    }
                    else st.notes.Add($"mesh {mesh.name}: submesh {s} is {sub.topology}, not written");
                    subs.Add("{\"start\":" + (indices.Count - count) + ",\"count\":" + count + "}");
                }

                var parts = new List<byte[]>();
                var names = new[] { "position", "normal", "uv0", "color", "index" };
                using (var v = new NativeArray<Vector3>(n, Allocator.Temp)) { d.GetVertices(v); parts.Add(Bytes(v)); }
                var format = "None";
                if (d.HasVertexAttribute(VertexAttribute.Normal))
                {
                    format = d.GetVertexAttributeFormat(VertexAttribute.Normal).ToString();
                    using (var v = new NativeArray<Vector3>(n, Allocator.Temp)) { d.GetNormals(v); parts.Add(Bytes(v)); }
                }
                else parts.Add(null);
                if (d.HasVertexAttribute(VertexAttribute.TexCoord0))
                    using (var v = new NativeArray<Vector2>(n, Allocator.Temp)) { d.GetUVs(0, v); parts.Add(Bytes(v)); }
                else parts.Add(null);
                if (d.HasVertexAttribute(VertexAttribute.Color))
                    using (var v = new NativeArray<Color32>(n, Allocator.Temp)) { d.GetColors(v); parts.Add(Bytes(v)); }
                else parts.Add(null);
                var ib = new byte[indices.Count * 4];
                Buffer.BlockCopy(indices.ToArray(), 0, ib, 0, ib.Length);
                parts.Add(ib);

                var size = parts.Sum(p => p == null ? 0L : p.Length);
                var chunk = ChunkName(st.chunk);
                if (Length(chunk) > 0 && Length(chunk) + size > ChunkLimit) chunk = ChunkName(++st.chunk);
                var offset = Length(chunk);
                var layout = new List<string>();
                var at = offset;
                var block = new byte[size];
                for (var i = 0; i < parts.Count; i++)
                {
                    if (parts[i] == null) { layout.Add("\"" + names[i] + "\":null"); continue; }
                    layout.Add("\"" + names[i] + "\":" + at);
                    Buffer.BlockCopy(parts[i], 0, block, (int)(at - offset), parts[i].Length);
                    at += parts[i].Length;
                }
                Append(chunk, block);
                Line("meshes.jsonl", "{\"key\":" + Str(plan.Key(mesh)) + ",\"name\":" + Str(mesh.name) + ",\"asset\":" + Str(AssetDatabase.GetAssetPath(mesh))
                    + ",\"vertices\":" + n + ",\"triangles\":" + indices.Count / 3 + ",\"chunk\":" + Str(chunk) + ",\"offset\":" + offset + ",\"bytes\":" + size
                    + ",\"layout\":{" + string.Join(",", layout) + "},\"normalFormat\":" + Str(format) + ",\"submeshes\":" + List(subs) + ",\"bounds\":" + Box(mesh.bounds) + "}");
            }
        }

        static string ChunkName(int i) => "geo_" + i.ToString("000") + ".bin";

        // ---------------------------------------------------------------- materials, textures, lights

        static void MaterialLine(Material m)
        {
            var shader = m.shader;
            var cull = "unknown";
            foreach (var name in new[] { "_Cull", "_CullMode" })
                if (cull == "unknown" && m.HasProperty(name))
                {
                    var c = Mathf.RoundToInt(m.GetFloat(name));
                    cull = c == 0 ? "Off" : c == 1 ? "Front" : c == 2 ? "Back" : "unknown";
                }
            var floats = new List<string>();
            var colors = new List<string>();
            var textures = new List<string>();
            for (var i = 0; i < shader.GetPropertyCount(); i++)
            {
                var name = shader.GetPropertyName(i);
                switch (shader.GetPropertyType(i))
                {
                    case ShaderPropertyType.Float:
                    case ShaderPropertyType.Range: floats.Add(Str(name) + ":" + Num(m.GetFloat(name))); break;
                    case ShaderPropertyType.Int: floats.Add(Str(name) + ":" + m.GetInteger(name)); break;
                    case ShaderPropertyType.Color:
                        var c = m.GetColor(name);
                        colors.Add(Str(name) + ":" + Arr(c.r, c.g, c.b, c.a));
                        break;
                    case ShaderPropertyType.Vector:
                        var v = m.GetVector(name);
                        colors.Add(Str(name) + ":" + Arr(v.x, v.y, v.z, v.w));
                        break;
                    case ShaderPropertyType.Texture:
                        var t = m.GetTexture(name);
                        if (t != null) textures.Add(Str(name) + ":{\"key\":" + Str(plan.Key(t)) + ",\"scale\":" + Vec(m.GetTextureScale(name)) + ",\"offset\":" + Vec(m.GetTextureOffset(name)) + "}");
                        break;
                }
            }
            Line("materials.jsonl", "{\"key\":" + Str(plan.Key(m)) + ",\"name\":" + Str(m.name) + ",\"asset\":" + Str(AssetDatabase.GetAssetPath(m))
                + ",\"shader\":" + Str(shader.name) + ",\"shaderAsset\":" + Str(AssetDatabase.GetAssetPath(shader)) + ",\"cull\":" + Str(cull)
                + ",\"renderQueue\":" + m.renderQueue + ",\"keywords\":" + List(m.shaderKeywords.OrderBy(k => k, StringComparer.Ordinal).Select(Str))
                + ",\"floats\":{" + string.Join(",", floats) + "},\"colors\":{" + string.Join(",", colors) + "},\"textures\":{" + string.Join(",", textures) + "}}");
        }

        static void TextureLine(Texture t)
        {
            var asset = AssetDatabase.GetAssetPath(t);
            string file = null;
            if (t is Texture2D && !Pictures.Contains(Path.GetExtension(asset).ToLowerInvariant()) && asset.EndsWith(".asset"))
            {
                var scale = Mathf.Min(1f, 1024f / Mathf.Max(t.width, t.height));
                int w = Mathf.Max(1, Mathf.RoundToInt(t.width * scale)), h = Mathf.Max(1, Mathf.RoundToInt(t.height * scale));
                var rt = RenderTexture.GetTemporary(w, h, 0, RenderTextureFormat.ARGB32);
                var before = RenderTexture.active;
                var copy = new Texture2D(w, h, TextureFormat.RGBA32, false);
                try
                {
                    Graphics.Blit(t, rt);
                    RenderTexture.active = rt;
                    copy.ReadPixels(new Rect(0, 0, w, h), 0, 0);
                    copy.Apply();
                    file = "tex/" + plan.Key(t).Replace(':', '_') + ".png";
                    Append(file, copy.EncodeToPNG());
                }
                finally
                {
                    RenderTexture.active = before;
                    RenderTexture.ReleaseTemporary(rt);
                    Object.DestroyImmediate(copy);
                }
            }
            Line("textures.jsonl", "{\"key\":" + Str(plan.Key(t)) + ",\"name\":" + Str(t.name) + ",\"asset\":" + Str(asset)
                + ",\"width\":" + t.width + ",\"height\":" + t.height + ",\"dimension\":" + Str(t.dimension.ToString())
                + ",\"wrap\":" + Str(t.wrapMode.ToString()) + ",\"file\":" + Str(file) + "}");
        }

        static void LightLine(Light l)
        {
            var c = l.color;
            Line("lights.jsonl", "{\"gid\":" + Str(plan.Gid(l.gameObject)) + ",\"path\":" + Str(PathOf(l.transform)) + ",\"type\":" + Str(l.type.ToString())
                + ",\"pos\":" + Vec(l.transform.position) + ",\"dir\":" + Vec(l.transform.forward) + ",\"range\":" + Num(l.range) + ",\"intensity\":" + Num(l.intensity)
                + ",\"color\":" + Arr(c.r, c.g, c.b) + ",\"enabled\":" + Flag(l.enabled && l.gameObject.activeInHierarchy)
                + ",\"shadows\":" + Str(l.shadows.ToString()) + ",\"spotAngle\":" + Num(l.spotAngle) + "}");
        }

        // ---------------------------------------------------------------- terrain and trees

        static void TerrainPart(int i)
        {
            var t = plan.terrain;
            if (t == null) { Append("terrain.json", Utf8.GetBytes("null")); return; }
            var d = t.terrainData;
            if (i == 0)
            {
                var res = d.heightmapResolution;
                var h = d.GetHeights(0, 0, res, res);
                var f = new float[res * res];
                for (var z = 0; z < res; z++)
                    for (var x = 0; x < res; x++) f[z * res + x] = h[z, x] * d.size.y;
                var b = new byte[f.Length * 4];
                Buffer.BlockCopy(f, 0, b, 0, b.Length);
                Append("terrain_heights.f32", b);
            }
            else if (i == 1)
            {
                var res = d.holesResolution;
                var h = d.GetHoles(0, 0, res, res);
                var b = new byte[res * res];
                for (var z = 0; z < res; z++)
                    for (var x = 0; x < res; x++) b[z * res + x] = (byte)(h[z, x] ? 1 : 0);
                Append("terrain_holes.u8", b);
            }
            else if (i == 2)
            {
                var res = d.alphamapResolution;
                var layers = d.alphamapLayers;
                var a = d.GetAlphamaps(0, 0, res, res);
                var b = new byte[res * res * layers];
                for (var z = 0; z < res; z++)
                    for (var x = 0; x < res; x++)
                        for (var l = 0; l < layers; l++) b[(z * res + x) * layers + l] = (byte)Mathf.Clamp(Mathf.RoundToInt(a[z, x, l] * 255), 0, 255);
                Append("terrain_splat.u8", b);
            }
            else
            {
                var layers = d.terrainLayers.Select(l => "{\"name\":" + Str(l.name) + ",\"diffuse\":" + Str(plan.Key(l.diffuseTexture)) + ",\"normal\":" + Str(plan.Key(l.normalMapTexture))
                    + ",\"tileSize\":" + Vec(l.tileSize) + ",\"tileOffset\":" + Vec(l.tileOffset) + "}");
                var collider = t.GetComponent<TerrainCollider>();
                Append("terrain.json", Utf8.GetBytes("{\"position\":" + Vec(t.transform.position) + ",\"size\":" + Vec(d.size) + ",\"heightRes\":" + d.heightmapResolution
                    + ",\"holesRes\":" + d.holesResolution + ",\"splatRes\":" + d.alphamapResolution + ",\"splatLayers\":" + d.alphamapLayers
                    + ",\"layers\":" + List(layers) + ",\"material\":" + Str(plan.Key(t.materialTemplate))
                    + ",\"colliderEnabled\":" + Flag(collider != null && collider.enabled)
                    + ",\"treePrototypes\":" + List(d.treePrototypes.Select(p => Prototype(p.prefab))) + "}"));
            }
        }

        static string Prototype(GameObject prefab)
        {
            var parts = new List<string>();
            var colliders = new List<string>();
            if (prefab != null)
            {
                var inverse = prefab.transform.worldToLocalMatrix;
                var lod = prefab.GetComponent<LODGroup>();
                var lods = lod == null ? new LOD[0] : lod.GetLODs();
                foreach (var r in prefab.GetComponentsInChildren<MeshRenderer>(true))
                {
                    var f = r.GetComponent<MeshFilter>();
                    if (f == null || f.sharedMesh == null) continue;
                    var level = Array.FindIndex(lods, l => l.renderers.Contains(r));
                    parts.Add("{\"mesh\":" + Str(plan.Key(f.sharedMesh)) + ",\"materials\":" + List(r.sharedMaterials.Select(m => Str(plan.Key(m))))
                        + ",\"matrix\":" + Matrix(inverse * r.transform.localToWorldMatrix) + ",\"level\":" + Mathf.Max(0, level) + "}");
                }
                foreach (var c in prefab.GetComponentsInChildren<Collider>(true))
                    colliders.Add(ColliderJson(c) + ",\"matrix\":" + Matrix(inverse * c.transform.localToWorldMatrix) + "}");
            }
            return "{\"prefab\":" + Str(prefab == null ? null : AssetDatabase.GetAssetPath(prefab)) + ",\"parts\":" + List(parts) + ",\"colliders\":" + List(colliders) + "}";
        }

        static void Trees(int block)
        {
            var t = plan.terrain;
            var d = t.terrainData;
            var text = new System.Text.StringBuilder();
            var end = Mathf.Min((block + 1) * TreeBlock, d.treeInstanceCount);
            for (var i = block * TreeBlock; i < end; i++)
            {
                var q = d.GetTreeInstance(i);
                var pos = Vector3.Scale(q.position, d.size) + t.transform.position;
                Color32 c = q.color;
                text.Append("{\"i\":").Append(i).Append(",\"prototype\":").Append(q.prototypeIndex).Append(",\"pos\":").Append(Vec(pos))
                    .Append(",\"rot\":").Append(Num(q.rotation)).Append(",\"width\":").Append(Num(q.widthScale)).Append(",\"height\":").Append(Num(q.heightScale))
                    .Append(",\"color\":[").Append(c.r).Append(',').Append(c.g).Append(',').Append(c.b).Append(',').Append(c.a).Append("]}\n");
            }
            Append("trees.jsonl", Utf8.GetBytes(text.ToString()));
        }

        // ---------------------------------------------------------------- hashes and manifest

        static void HashStep()
        {
            var i = st.hashes.Count;
            if (i >= st.files.Count) return;
            if (hash == null || hashFile != i)
            {
                hash = IncrementalHash.CreateHash(HashAlgorithmName.SHA256);
                hashFile = i;
                hashAt = 0;
            }
            using (var f = File.OpenRead(st.folder + "/" + st.files[i]))
            {
                f.Position = hashAt;
                var buffer = new byte[(int)Math.Min(HashBlock, f.Length - hashAt)];
                var read = 0;
                while (read < buffer.Length) read += f.Read(buffer, read, buffer.Length - read);
                hash.AppendData(buffer);
                hashAt += read;
                if (hashAt >= f.Length)
                {
                    st.hashes.Add(Hex(hash.GetHashAndReset()));
                    hash = null;
                }
            }
            // the phase index does not count blocks: stay here until every file has its hash
            if (st.hashes.Count < st.files.Count) st.index = st.hashes.Count - 1;
        }

        static void Manifest()
        {
            var active = plan.entries.Where(e => e.active).ToList();
            var scene = CountScene(out var notes);
            var files = st.files.Select((f, i) => "{\"name\":" + Str(f) + ",\"bytes\":" + st.lengths[i] + ",\"sha256\":" + Str(st.hashes[i]) + "}");
            st.finished = Now();
            var allNotes = st.notes.Concat(notes).Distinct();
            File.WriteAllText(st.folder + "/manifest.json", "{\"format\":\"map-scene-export\",\"formatVersion\":1,\"section\":" + Str(st.section)
                + ",\"complete\":true,\"unity\":" + Str(Application.unityVersion) + ",\"scenePath\":" + Str(ScenePath) + ",\"sceneSha256\":" + Str(st.sceneSha)
                + ",\"sceneDirty\":" + Flag(UnityEngine.SceneManagement.SceneManager.GetActiveScene().isDirty)
                + ",\"started\":" + Str(st.started) + ",\"finished\":" + Str(st.finished) + ",\"resumes\":" + st.resumes
                + ",\"longestStepSeconds\":" + Num((float)st.longestStep) + ",\"ownBounds\":" + Box(plan.ownBounds) + ",\"contextMargin\":0"
                + ",\"notExported\":[\"grass and detail cover\",\"particle meshes\"],\"notes\":" + List(allNotes.Select(Str))
                + ",\"files\":" + List(files)
                + ",\"counts\":{\"own\":" + active.Count + ",\"context\":0" + ",\"inactive\":" + (plan.entries.Count - active.Count)
                + ",\"meshes\":" + plan.meshes.Count + ",\"materials\":" + plan.materials.Count + ",\"textures\":" + plan.textures.Count
                + ",\"trees\":" + (plan.terrain == null ? 0 : plan.terrain.terrainData.treeInstanceCount) + ",\"lights\":" + plan.lights.Count + "}"
                + ",\"scene\":{\"activeRenderers\":" + scene[0] + ",\"activeColliders\":" + scene[1] + "}}", Utf8);
        }

        /// <summary>The second, independent pass: what the loaded scene draws and blocks, not what the writer listed.</summary>
        static int[] CountScene(out List<string> notes)
        {
            var total = new int[2];
            bool Counted(GameObject go) => go.activeInHierarchy && !cfg.skipRootSuffixes.Any(x => go.transform.root.name.EndsWith(x)) && (go.hideFlags & HideFlags.DontSave) == 0;
            var empty = 0;
            foreach (var r in Object.FindObjectsByType<MeshRenderer>())
            {
                if (!r.enabled || !Counted(r.gameObject)) continue;
                var f = r.GetComponent<MeshFilter>();
                if (f == null || f.sharedMesh == null) { empty++; continue; }
                total[0]++;
            }
            foreach (var c in Object.FindObjectsByType<Collider>())
                if (c.enabled && !(c is TerrainCollider) && Counted(c.gameObject)) total[1]++;
            var skinned = Object.FindObjectsByType<SkinnedMeshRenderer>().Count(s => s.enabled && Counted(s.gameObject));
            notes = new List<string>();
            if (empty > 0) notes.Add(empty + " enabled MeshRenderers without a mesh");
            if (skinned > 0) notes.Add(skinned + " SkinnedMeshRenderers, not exported");
            return total;
        }
    }
}
