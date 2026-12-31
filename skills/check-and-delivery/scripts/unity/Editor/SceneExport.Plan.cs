using System;
using System.Collections.Generic;
using System.Linq;
using UnityEditor;
using UnityEngine;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;

namespace MapTools.Editor
{
    // What is written. The plan is rebuilt from the saved scene after a reload; its order is always the same.
    public static partial class SceneExport
    {
        class Entry
        {
            public GameObject go;
            public string section, path;
            public bool active;
        }

        class Plan
        {
            public readonly List<Entry> entries = new List<Entry>();
            public readonly List<LODGroup> lods = new List<LODGroup>();
            public readonly List<Mesh> meshes = new List<Mesh>();
            public readonly List<Material> materials = new List<Material>();
            public readonly List<Texture> textures = new List<Texture>();
            public readonly List<Light> lights = new List<Light>();
            public readonly List<string> markers = new List<string>();
            public readonly List<string> roots = new List<string>();
            public Terrain terrain;
            public Bounds ownBounds;
            public readonly Dictionary<GameObject, Entry> listed = new Dictionary<GameObject, Entry>();
            readonly Dictionary<Object, string> keys = new Dictionary<Object, string>();
            readonly Dictionary<Object, string> gids = new Dictionary<Object, string>();
            readonly HashSet<Object> seen = new HashSet<Object>();

            public static List<GameObject> Roots() => SceneManager.GetActiveScene().GetRootGameObjects()
                .Where(r => r.activeSelf && !cfg.skipRootSuffixes.Any(x => r.name.EndsWith(x)) && (r.hideFlags & HideFlags.DontSave) == 0).ToList();

            static void Walk(Transform t, List<GameObject> into)
            {
                if ((t.gameObject.hideFlags & HideFlags.DontSave) != 0) return;
                into.Add(t.gameObject);
                foreach (Transform c in t) Walk(c, into);
            }

            public static Plan Build(string section)
            {
                var p = new Plan();
                var lodGroups = new List<LODGroup>();
                var found = false;
                foreach (var root in Roots())
                {
                    var under = new List<GameObject>();
                    Walk(root.transform, under);
                    foreach (var go in under)
                    {
                        p.lights.AddRange(go.GetComponents<Light>());
                        var lod = go.GetComponent<LODGroup>();
                        if (lod != null) lodGroups.Add(lod);
                        if (go.GetComponent<MeshRenderer>() == null && go.GetComponent<Collider>() == null && lod == null && go.GetComponent<ParticleSystem>() == null) continue;
                        var active = go.activeInHierarchy;
                        if (!active && go.GetComponent<MeshRenderer>() == null && go.GetComponent<Collider>() == null) continue;
                        var e = new Entry { go = go, active = active, section = section, path = PathOf(go.transform) };
                        p.entries.Add(e);
                        p.listed[go] = e;
                        if (!active) continue;
                        foreach (var b in BoundsOf(go))
                        {
                            if (!found) p.ownBounds = b;
                            else p.ownBounds.Encapsulate(b);
                            found = true;
                        }
                    }
                }

                p.lods.AddRange(lodGroups.Where(g => g.GetLODs().Any(l => l.renderers.Any(r => r != null && p.listed.ContainsKey(r.gameObject)))));
                p.Markers();
                p.terrain = Terrain.activeTerrain;

                foreach (var e in p.entries.Where(x => x.active))
                {
                    var r = e.go.GetComponent<MeshRenderer>();
                    var f = e.go.GetComponent<MeshFilter>();
                    if (r != null && f != null && f.sharedMesh != null)
                    {
                        p.Add(f.sharedMesh);
                        foreach (var m in r.sharedMaterials) p.Add(m);
                    }
                    foreach (var c in e.go.GetComponents<MeshCollider>()) p.Add(c.sharedMesh);
                }
                if (p.terrain != null)
                {
                    foreach (var tree in p.terrain.terrainData.treePrototypes)
                    {
                        if (tree.prefab == null) continue;
                        foreach (var r in tree.prefab.GetComponentsInChildren<MeshRenderer>(true))
                        {
                            var f = r.GetComponent<MeshFilter>();
                            if (f == null || f.sharedMesh == null) continue;
                            p.Add(f.sharedMesh);
                            foreach (var m in r.sharedMaterials) p.Add(m);
                        }
                        foreach (var c in tree.prefab.GetComponentsInChildren<MeshCollider>(true)) p.Add(c.sharedMesh);
                    }
                    p.Add(p.terrain.materialTemplate);
                    foreach (var l in p.terrain.terrainData.terrainLayers)
                    {
                        p.Add(l.diffuseTexture);
                        p.Add(l.normalMapTexture);
                    }
                }
                return p;
            }

            void Add(Mesh m)
            {
                if (m != null && seen.Add(m)) meshes.Add(m);
            }

            void Add(Texture t)
            {
                if (t != null && seen.Add(t)) textures.Add(t);
            }

            void Add(Material m)
            {
                if (m == null || !seen.Add(m)) return;
                materials.Add(m);
                foreach (var name in m.GetTexturePropertyNames()) Add(m.GetTexture(name));
            }

            public string Key(Object o)
            {
                if (o == null) return null;
                if (keys.TryGetValue(o, out var k)) return k;
                if (AssetDatabase.TryGetGUIDAndLocalFileIdentifier(o, out var guid, out long local) && !string.IsNullOrEmpty(guid) && guid.Trim('0').Length > 0)
                    k = guid + "_" + local.ToString(System.Globalization.CultureInfo.InvariantCulture);
                else k = "scene_" + GlobalObjectId.GetGlobalObjectIdSlow(o).ToString();
                keys[o] = k;
                return k;
            }

            public string Gid(GameObject go)
            {
                if (gids.TryGetValue(go, out var g)) return g;
                // in groups of 200, from the place of this object in the list on
                var at = listed.TryGetValue(go, out var e) ? entries.IndexOf(e) : -1;
                var batch = at < 0 ? new Object[] { go }
                    : entries.Skip(at).Take(200).Select(x => (Object)x.go).Where(x => !gids.ContainsKey(x)).ToArray();
                var ids = new GlobalObjectId[batch.Length];
                GlobalObjectId.GetGlobalObjectIdsSlow(batch, ids);
                for (var i = 0; i < batch.Length; i++) gids[batch[i]] = ids[i].ToString();
                return gids[go];
            }

            void Markers()
            {
                foreach (var root in Roots())
                {
                    var under = new List<GameObject>();
                    Walk(root.transform, under);
                    foreach (var go in under)
                    {
                        if (go.name == cfg.playerStartName) markers.Add(Marker("player_start", go));
                        if (go.name == cfg.walkPathName)
                            foreach (Transform c in go.transform) markers.Add(Marker("walk_path", c.gameObject));
                        if (go.GetComponent<Camera>() != null) markers.Add(Marker("camera", go));
                    }
                }
            }

            static string Marker(string kind, GameObject go) =>
                "{\"kind\":" + Str(kind) + ",\"path\":" + Str(PathOf(go.transform)) + ",\"pos\":" + Vec(go.transform.position) + "}";
        }

        static string PathOf(Transform t) => t.parent == null ? t.name : PathOf(t.parent) + "/" + t.name;

        /// <summary>World boxes of what this object draws and blocks, from shared data, so that switched-off parts count too.</summary>
        static IEnumerable<Bounds> BoundsOf(GameObject go)
        {
            var m = go.transform.localToWorldMatrix;
            var f = go.GetComponent<MeshFilter>();
            if (go.GetComponent<MeshRenderer>() != null && f != null && f.sharedMesh != null) yield return Moved(f.sharedMesh.bounds, m);
            foreach (var c in go.GetComponents<Collider>())
            {
                if (c is MeshCollider mc) { if (mc.sharedMesh != null) yield return Moved(mc.sharedMesh.bounds, m); }
                else if (c is BoxCollider b) yield return Moved(new Bounds(b.center, b.size), m);
                else if (c is SphereCollider s) yield return Moved(new Bounds(s.center, Vector3.one * s.radius * 2), m);
                else if (c is CapsuleCollider k)
                {
                    var size = Vector3.one * k.radius * 2;
                    size[k.direction] = Mathf.Max(k.height, k.radius * 2);
                    yield return Moved(new Bounds(k.center, size), m);
                }
                else if (c is TerrainCollider t) { if (t.terrainData != null) yield return Moved(t.terrainData.bounds, Matrix4x4.Translate(go.transform.position)); }
                else yield return new Bounds(go.transform.position, Vector3.one);
            }
        }

        static Bounds Moved(Bounds b, Matrix4x4 m)
        {
            var c = m.MultiplyPoint3x4(b.center);
            var e = b.extents;
            var x = new Vector3(
                Mathf.Abs(m.m00) * e.x + Mathf.Abs(m.m01) * e.y + Mathf.Abs(m.m02) * e.z,
                Mathf.Abs(m.m10) * e.x + Mathf.Abs(m.m11) * e.y + Mathf.Abs(m.m12) * e.z,
                Mathf.Abs(m.m20) * e.x + Mathf.Abs(m.m21) * e.y + Mathf.Abs(m.m22) * e.z);
            return new Bounds(c, x * 2);
        }
    }
}
