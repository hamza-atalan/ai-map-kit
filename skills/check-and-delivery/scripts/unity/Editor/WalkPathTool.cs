using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace MapTools.Editor
{
    /// <summary>
    /// Read-only walk and structure check. It never moves or fixes anything.
    ///  - Path: the ordered children of the "WalkPath" object are walked every 2 m with the player capsule.
    ///    Reports blocked, step too high (jump needed / unreachable), drop, slope.
    ///  - Structure: every piece is checked for floating, overlap (reported only) and seams between wall/floor pieces.
    ///    Wall / floor / stair are known from the name (W1.., F1.., "Wall", "Floor", "Stair").
    ///  - Screenshots at every waypoint and a Markdown report. Names, sizes and folders: map_tools.json.
    /// Overlap is found from mesh corners: two crossing pieces with no corner inside the other are missed.
    /// Own overlap code: Physics.ComputePenetration does not support non-convex mesh colliders.
    /// </summary>
    public static class WalkPathTool
    {
        static MapToolsConfig cfg = MapToolsConfig.Load();
        static float CapH => cfg.height; static float CapR => cfg.radius; static float StepOff => cfg.stepOffset;
        static float SlopeMax => cfg.slopeLimit; static float JumpMax => cfg.jumpHeight;
        // ---- sampling ----
        const float SampleStep = 2f;      // path sample spacing
        const float FineStep = 0.25f;     // ground profile resolution used for step/slope detection between samples
        // ---- structure thresholds ----
        const float FloatGap = 0.15f, OverlapDepth = 0.10f, SeamMin = 0.02f, SeamMax = 0.5f;

        class Issue { public string Check, Kind, Detail, Tag; public Vector3 Pos; }

        static string TagOf(Piece p) { return p.Kind; }      // only groups the overlap rows of the report
        class Piece
        {
            public Transform T; public string Name, Group, Kind; public Bounds B;
            public List<Collider> Cols = new List<Collider>(); public List<Vector3> Verts = new List<Vector3>();
        }

        [MenuItem("MapTools/Walk Path", false, 201)]
        static void Menu()
        {
            var s = Run(true);
            Debug.Log("[WalkPath]\n" + s);
        }

        // ================================================================= entry
        public static string Run(bool screenshots)
        {
            cfg = MapToolsConfig.Load();
            var scene = EditorSceneManager.GetActiveScene();
            var pathGo = GameObject.Find(cfg.walkPathName);
            if (pathGo == null || pathGo.transform.childCount < 2) return "[WalkPath] Need a scene object named " + cfg.walkPathName + " with at least 2 child transforms.";

            bool oldBack = Physics.queriesHitBackfaces;
            Physics.SyncTransforms();
            ulong hashBefore = SceneHash(scene); bool dirtyBefore = scene.isDirty;
            var issues = new List<Issue>();
            var wps = new List<Transform>(); foreach (Transform c in pathGo.transform) wps.Add(c);

            // -------- path
            var wpGround = new List<Vector3>(); int sampleCount; float pathLen;
            WalkPath(wps, issues, wpGround, out sampleCount, out pathLen);

            // -------- structure
            var pieces = new List<Piece>();
            foreach (var root in Roots(scene)) if (root != pathGo.transform) pieces.AddRange(CollectPieces(root));
            var thinly = new List<Issue>();
            CheckFloating(pieces, issues, thinly);
            CheckOverlap(pieces, issues);
            CheckSeams(pieces, issues);
            Physics.queriesHitBackfaces = oldBack;
            string selfTest = SelfTest();
            Physics.queriesHitBackfaces = oldBack;

            // -------- screenshots
            string shotDir = null; var shots = new List<string>();
            if (screenshots) shotDir = TakeShots(scene.name, wps, wpGround, shots);

            // -------- verify read-only
            Physics.SyncTransforms();
            ulong hashAfter = SceneHash(scene); bool dirtyAfter = scene.isDirty;
            string report = WriteReport(scene.name, wps, sampleCount, pathLen, pieces, issues, thinly, shotDir, shots, hashBefore == hashAfter && dirtyBefore == dirtyAfter, selfTest);
            return Summary(scene.name, issues, pieces.Count, sampleCount, pathLen, report, hashBefore == hashAfter && dirtyBefore == dirtyAfter) + "self-test:\n" + selfTest;
        }

        // ================================================================= path walk
        static bool Ground(float x, float z, float refY, out Vector3 point, out Vector3 normal, out Collider col)
        {
            var o = new Vector3(x, refY + 2.2f, z);
            if (Physics.Raycast(o, Vector3.down, out var h, 600f, ~0, QueryTriggerInteraction.Ignore)) { point = h.point; normal = h.normal; col = h.collider; return true; }
            point = new Vector3(x, refY, z); normal = Vector3.up; col = null; return false;
        }

        static void WalkPath(List<Transform> wps, List<Issue> issues, List<Vector3> wpGround, out int sampleCount, out float pathLen)
        {
            sampleCount = 0; pathLen = 0f;
            Vector3 g0; Vector3 n0; Collider c0;
            Ground(wps[0].position.x, wps[0].position.z, wps[0].position.y, out g0, out n0, out c0);
            wpGround.Add(g0);
            Vector3 prevSample = g0; float prevFineG = g0.y;
            Vector3 prevFinePos = g0;
            for (int i = 0; i < wps.Count - 1; i++)
            {
                var a = wps[i].position; var b = wps[i + 1].position;
                var flat = new Vector3(b.x - a.x, 0f, b.z - a.z); float len = flat.magnitude; if (len < 0.01f) { wpGround.Add(prevSample); continue; }
                var dir = flat / len;
                float nextSample = SampleStep;
                for (float s = FineStep; s <= len + 1e-4f; s += FineStep)
                {
                    float ss = Mathf.Min(s, len);
                    float x = a.x + dir.x * ss, z = a.z + dir.z * ss;
                    Vector3 gp, gn; Collider gc;
                    bool ok = Ground(x, z, prevFineG, out gp, out gn, out gc);
                    string cn = gc != null ? ShortPath(gc.transform) : "none";
                    if (!ok) AddMerged(issues, "step", "no ground", gp, "no collider below " + gp.ToString("F1"));
                    float dh = gp.y - prevFineG;
                    if (dh > StepOff + 0.001f)
                    {
                        string kind = dh <= JumpMax ? "jump needed" : "unreachable";
                        AddMerged(issues, "step", kind, gp, "rise " + dh.ToString("F2") + " m at " + cn);
                    }
                    else if (dh < -JumpMax) AddMerged(issues, "drop", "drop", gp, "fall " + (-dh).ToString("F2") + " m at " + cn);
                    float slope = Vector3.Angle(Vector3.up, gn);
                    if (slope > SlopeMax) AddMerged(issues, "slope", "slope " + slope.ToString("F0") + " deg", gp, cn);
                    prevFineG = gp.y;

                    bool lastOfSeg = ss >= len - 1e-4f;
                    if (ss + 1e-4f >= nextSample || lastOfSeg)
                    {
                        sampleCount++;
                        BlockedCheck(prevSample, gp, issues);
                        prevSample = gp; nextSample += SampleStep;
                        pathLen += 0f;
                    }
                    if (lastOfSeg) break;
                }
                pathLen += len;
                wpGround.Add(prevSample);
            }
        }

        static void BlockedCheck(Vector3 from, Vector3 to, List<Issue> issues)
        {
            var flat = new Vector3(to.x - from.x, 0f, to.z - from.z); float d = flat.magnitude; if (d < 0.01f) return;
            float baseY = Mathf.Max(from.y, to.y);
            float r = CapR * 0.95f;
            var p0 = new Vector3(from.x, baseY + StepOff + r, from.z);
            var p1 = new Vector3(from.x, baseY + CapH - r, from.z);
            if (Physics.CapsuleCast(p0, p1, r, flat / d, out var hit, d, ~0, QueryTriggerInteraction.Ignore))
                AddMerged(issues, "blocked", "blocked", hit.point, ShortPath(hit.collider.transform) + " (cast)");
            var q0 = new Vector3(to.x, baseY + StepOff + r, to.z); var q1 = new Vector3(to.x, baseY + CapH - r, to.z);
            var ov = Physics.OverlapCapsule(q0, q1, r, ~0, QueryTriggerInteraction.Ignore);
            if (ov.Length > 0)
            {
                // deterministic: the alphabetically first collider path
                string best = null; foreach (var c in ov) { var p = ShortPath(c.transform); if (best == null || string.CompareOrdinal(p, best) < 0) best = p; }
                AddMerged(issues, "blocked", "blocked", to, best + " (inside)");
            }
        }

        static void AddMerged(List<Issue> list, string check, string kind, Vector3 pos, string detail)
        {
            for (int i = list.Count - 1; i >= 0 && i >= list.Count - 4; i--)
            {
                var l = list[i];
                if (l.Check == check && l.Kind == kind && (l.Pos - pos).sqrMagnitude < 2.6f) return;   // same obstacle seen from the next sample
            }
            list.Add(new Issue { Check = check, Kind = kind, Pos = pos, Detail = detail });
        }

        // ================================================================= pieces
        static IEnumerable<Transform> Roots(UnityEngine.SceneManagement.Scene scene)
        {
            foreach (var r in scene.GetRootGameObjects())
            {
                if (!r.activeInHierarchy || (cfg.rootName != "" && r.name != cfg.rootName)) continue;
                if (cfg.skipRootSuffixes.Any(x => r.name.EndsWith(x))) continue;
                yield return r.transform;
            }
        }

        static bool IsContainer(Transform t) { return t.name.StartsWith(cfg.groupPrefix) && t.childCount >= 2; }

        static List<Piece> CollectPieces(Transform root)
        {
            var map = new Dictionary<Transform, Piece>(); var order = new List<Piece>();
            var meshCache = new Dictionary<Mesh, Vector3[]>();
            foreach (var mr in root.GetComponentsInChildren<MeshRenderer>(false))
            {
                if (!mr.enabled) continue;
                var mf = mr.GetComponent<MeshFilter>(); if (mf == null || mf.sharedMesh == null) continue;
                var lg = mr.GetComponentInParent<LODGroup>();
                if (lg != null) { var lods = lg.GetLODs(); bool in0 = false; if (lods.Length > 0) foreach (var r in lods[0].renderers) if (r == mr) in0 = true; if (!in0) continue; }
                var node = mr.transform;
                while (node.parent != null && node.parent != root && !IsContainer(node.parent)) node = node.parent;
                if (node.parent == null || node == root) continue;
                bool skip = false; foreach (var k in cfg.skipNames) if (node.name.IndexOf(k, StringComparison.OrdinalIgnoreCase) >= 0) skip = true;
                if (skip || node.GetComponentInChildren<ParticleSystem>(true) != null) continue;
                Piece p;
                if (!map.TryGetValue(node, out p))
                {
                    p = new Piece { T = node, Name = node.name, Group = node.parent.name, B = mr.bounds };
                    var src = PrefabUtility.GetCorrespondingObjectFromOriginalSource(node.gameObject);
                    string n = src != null ? src.name : node.name;
                    p.Kind = Regex.IsMatch(node.name, @"^W\d") || n.Contains("Wall") || node.name.StartsWith("Gate") ? "wall"
                           : Regex.IsMatch(node.name, @"^F\d") || n.Contains("Floor") ? "floor"
                           : n.Contains("Stair") || node.name.StartsWith("Stair") ? "stair" : "other";
                    map[node] = p; order.Add(p);
                    foreach (var c in node.GetComponentsInChildren<Collider>(false)) if (c.enabled && !c.isTrigger) p.Cols.Add(c);
                }
                else p.B.Encapsulate(mr.bounds);
                Vector3[] verts;
                if (!meshCache.TryGetValue(mf.sharedMesh, out verts)) { try { verts = mf.sharedMesh.vertices; } catch { verts = null; } meshCache[mf.sharedMesh] = verts; }
                var m = mf.transform.localToWorldMatrix;
                if (verts != null) { int stride = Mathf.Max(1, verts.Length / 160); for (int i = 0; i < verts.Length; i += stride) p.Verts.Add(m.MultiplyPoint3x4(verts[i])); }
                else { var bb = mf.sharedMesh.bounds; for (int i = 0; i < 8; i++) p.Verts.Add(m.MultiplyPoint3x4(bb.center + Vector3.Scale(bb.extents, new Vector3((i & 1) * 2 - 1, ((i >> 1) & 1) * 2 - 1, ((i >> 2) & 1) * 2 - 1)))); }
            }
            order.Sort((x, y) => { int c = string.CompareOrdinal(x.Group, y.Group); return c != 0 ? c : string.CompareOrdinal(x.Name + x.T.position.ToString("F2"), y.Name + y.T.position.ToString("F2")); });
            return order;
        }

        // ================================================================= floating
        static void CheckFloating(List<Piece> pieces, List<Issue> issues, List<Issue> thinly)
        {
            var terrain = Terrain.activeTerrain;
            foreach (var p in pieces)
            {
                if (p.Verts.Count == 0) continue;
                float ymin = float.MaxValue; foreach (var v in p.Verts) ymin = Mathf.Min(ymin, v.y);
                var cand = new List<Vector3>(); foreach (var v in p.Verts) if (v.y < ymin + 0.12f) cand.Add(v);
                var chosen = new List<Vector3> { cand[0] };
                while (chosen.Count < 8 && chosen.Count < cand.Count)
                {
                    float best = -1f; int bi = -1;
                    for (int i = 0; i < cand.Count; i++) { float md = float.MaxValue; foreach (var c in chosen) md = Mathf.Min(md, (cand[i] - c).sqrMagnitude); if (md > best) { best = md; bi = i; } }
                    if (best < 0.04f) break; chosen.Add(cand[bi]);
                }
                int supported = 0; float minGap = float.MaxValue;
                foreach (var q in chosen)
                {
                    float gap = SupportGap(p, q, terrain);
                    minGap = Mathf.Min(minGap, gap);
                    if (gap <= FloatGap) supported++;
                }
                if (supported == 0)
                    issues.Add(new Issue { Check = "floating", Kind = "floating", Pos = p.B.center - new Vector3(0, p.B.extents.y, 0), Detail = p.Group + "/" + p.Name + " lowest points " + (minGap > 500f ? "have no ground below" : minGap.ToString("F2") + " m above the nearest support") });
                else if (supported * 4 < chosen.Count)
                    thinly.Add(new Issue { Check = "thin", Kind = "thin support", Pos = p.B.center - new Vector3(0, p.B.extents.y, 0), Detail = p.Group + "/" + p.Name + " supported at " + supported + " of " + chosen.Count + " low points" });
            }
        }

        // gap between a point on the piece's underside and the nearest surface below it (<= 0 means touching or embedded)
        static float SupportGap(Piece self, Vector3 q, Terrain terrain)
        {
            if (terrain != null) { float th = terrain.SampleHeight(q) + terrain.transform.position.y; if (q.y - th <= FloatGap) return Mathf.Max(0f, q.y - th); }
            foreach (var c in Physics.OverlapSphere(q, 0.06f, ~0, QueryTriggerInteraction.Ignore)) if (!c.transform.IsChildOf(self.T)) return 0f;
            float best = float.MaxValue;
            foreach (var h in Physics.RaycastAll(q + Vector3.up * 0.02f, Vector3.down, 300f, ~0, QueryTriggerInteraction.Ignore))
            {
                if (h.collider.transform.IsChildOf(self.T)) continue;
                best = Mathf.Min(best, q.y - h.point.y);
            }
            return best;
        }

        // ================================================================= overlap
        static readonly Vector3[] Axes = { Vector3.right, Vector3.left, Vector3.up, Vector3.down, Vector3.forward, Vector3.back };

        // is p inside the solid of c, and how deep (shortest of the six axis exits)?
        static bool InsideSolid(Collider c, Vector3 p, out float depth)
        {
            depth = float.MaxValue;
            var mc = c as MeshCollider;
            if (mc != null && !mc.convex)
            {
                int vote = 0;
                foreach (var d in Axes)
                {
                    var ray = new Ray(p, (d + new Vector3(0.0031f, 0.0047f, 0.0023f)).normalized);
                    Physics.queriesHitBackfaces = false; bool hf = c.Raycast(ray, out var hF, 30f);
                    Physics.queriesHitBackfaces = true; bool ht = c.Raycast(ray, out var hT, 30f);
                    if (ht && (!hf || hF.distance > hT.distance + 0.001f)) { vote++; depth = Mathf.Min(depth, hT.distance); }
                }
                Physics.queriesHitBackfaces = false;
                return vote >= 4;
            }
            if ((c.ClosestPoint(p) - p).sqrMagnitude > 1e-6f) return false;
            foreach (var d in Axes)
            {
                var far = p + d * 40f; var ray = new Ray(far, -d);
                if (c.Raycast(ray, out var hit, 40f)) depth = Mathf.Min(depth, 40f - hit.distance);
            }
            return true;
        }

        static float DepthOf(Piece a, Piece b, Bounds zone)
        {
            float best = 0f;
            foreach (var v in a.Verts)
            {
                if (!zone.Contains(v)) continue;
                foreach (var c in b.Cols)
                {
                    float d; if (!c.bounds.Contains(v)) continue;
                    if (InsideSolid(c, v, out d)) { best = Mathf.Max(best, d); break; }
                }
            }
            return best;
        }

        static void CheckOverlap(List<Piece> pieces, List<Issue> issues)
        {
            for (int i = 0; i < pieces.Count; i++)
                for (int j = i + 1; j < pieces.Count; j++)
                {
                    var a = pieces[i]; var b = pieces[j];
                    var ba = a.B; var bb = b.B;
                    float ox = Mathf.Min(ba.max.x, bb.max.x) - Mathf.Max(ba.min.x, bb.min.x);
                    float oy = Mathf.Min(ba.max.y, bb.max.y) - Mathf.Max(ba.min.y, bb.min.y);
                    float oz = Mathf.Min(ba.max.z, bb.max.z) - Mathf.Max(ba.min.z, bb.min.z);
                    if (ox < OverlapDepth || oy < OverlapDepth || oz < OverlapDepth) continue;
                    var zmin = new Vector3(Mathf.Max(ba.min.x, bb.min.x), Mathf.Max(ba.min.y, bb.min.y), Mathf.Max(ba.min.z, bb.min.z));
                    var zmax = new Vector3(Mathf.Min(ba.max.x, bb.max.x), Mathf.Min(ba.max.y, bb.max.y), Mathf.Min(ba.max.z, bb.max.z));
                    var zone = new Bounds((zmin + zmax) * 0.5f, zmax - zmin);
                    float d = Mathf.Max(DepthOf(a, b, zone), DepthOf(b, a, zone));
                    if (d > OverlapDepth)
                    {
                        string ta = TagOf(a), tb = TagOf(b); string tag = string.CompareOrdinal(ta, tb) <= 0 ? ta + " x " + tb : tb + " x " + ta;
                        issues.Add(new Issue { Check = "overlap", Kind = "overlap", Tag = tag, Pos = zone.center, Detail = a.Group + "/" + a.Name + "  x  " + b.Group + "/" + b.Name + "  depth " + d.ToString("F2") + " m" });
                    }
                }
        }

        // ================================================================= seams
        static float AxisGap(float amin, float amax, float bmin, float bmax) { return Mathf.Max(0f, Mathf.Max(amin - bmax, bmin - amax)); }
        // overlap length on one axis; the separating axis (gap > 0) is exempt
        static float OverlapLen(float amin, float amax, float bmin, float bmax, float gap) { return gap > 0.005f ? 999f : Mathf.Min(amax, bmax) - Mathf.Max(amin, bmin); }

        static void CheckSeams(List<Piece> pieces, List<Issue> issues)
        {
            for (int i = 0; i < pieces.Count; i++)
                for (int j = i + 1; j < pieces.Count; j++)
                {
                    var a = pieces[i]; var b = pieces[j];
                    if (a.Group != b.Group) continue;
                    if ((a.Kind != "wall" && a.Kind != "floor") || (b.Kind != "wall" && b.Kind != "floor")) continue;
                    float gx = AxisGap(a.B.min.x, a.B.max.x, b.B.min.x, b.B.max.x), gy = AxisGap(a.B.min.y, a.B.max.y, b.B.min.y, b.B.max.y), gz = AxisGap(a.B.min.z, a.B.max.z, b.B.min.z, b.B.max.z);
                    int sep = 0; float gap = 0f; if (gx > 0.005f) { sep++; gap = gx; } if (gy > 0.005f) { sep++; gap = gy; } if (gz > 0.005f) { sep++; gap = gz; }
                    if (sep != 1 || gap < SeamMin || gap > SeamMax) continue;     // face-to-face gap only (one separating axis)
                    if (OverlapLen(a.B.min.x, a.B.max.x, b.B.min.x, b.B.max.x, gx) < 0.5f || OverlapLen(a.B.min.y, a.B.max.y, b.B.min.y, b.B.max.y, gy) < 0.5f || OverlapLen(a.B.min.z, a.B.max.z, b.B.min.z, b.B.max.z, gz) < 0.5f) continue;   // diagonal / other-level neighbours are not seams
                    issues.Add(new Issue { Check = "seam", Kind = "seam", Pos = (a.B.center + b.B.center) * 0.5f, Detail = a.Name + " <-> " + b.Name + " gap " + gap.ToString("F2") + " m (" + a.Kind + "/" + b.Kind + ")" });
                }
        }

        // ================================================================= screenshots
        static string TakeShots(string sceneName, List<Transform> wps, List<Vector3> wpGround, List<string> shots)
        {
            string dir = Path.GetFullPath(Path.Combine(cfg.reportDir, "walk", sceneName, DateTime.Now.ToString("yyyyMMdd-HHmmss")));
            Directory.CreateDirectory(dir);
            var go = new GameObject("TempWalkCam") { hideFlags = HideFlags.HideAndDontSave };
            var cam = go.AddComponent<Camera>(); cam.fieldOfView = 70f; cam.nearClipPlane = 0.1f; cam.farClipPlane = 3000f; cam.clearFlags = CameraClearFlags.Skybox; cam.enabled = false;
            cam.GetUniversalAdditionalCameraData().renderPostProcessing = true;
            var body = GameObject.CreatePrimitive(PrimitiveType.Capsule); body.hideFlags = HideFlags.HideAndDontSave;
            UnityEngine.Object.DestroyImmediate(body.GetComponent<Collider>());
            body.transform.localScale = new Vector3(CapR * 2f, CapH * 0.5f, CapR * 2f);
            var rend = body.GetComponent<Renderer>(); rend.sharedMaterial = new Material(rend.sharedMaterial) { color = new Color(0.95f, 0.55f, 0.15f) };
            var rt = new RenderTexture(1280, 720, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            var tex = new Texture2D(1280, 720, TextureFormat.RGB24, false);
            try
            {
                for (int i = 0; i < wps.Count; i++)
                {
                    var g = wpGround[Mathf.Min(i, wpGround.Count - 1)];
                    Vector3 fwd;
                    if (i + 1 < wps.Count) fwd = new Vector3(wps[i + 1].position.x - wps[i].position.x, 0f, wps[i + 1].position.z - wps[i].position.z);
                    else fwd = new Vector3(wps[i].position.x - wps[Mathf.Max(0, i - 1)].position.x, 0f, wps[i].position.z - wps[Mathf.Max(0, i - 1)].position.z);
                    if (fwd.sqrMagnitude < 1e-4f) fwd = Vector3.forward; fwd.Normalize();
                    string nm = i.ToString("D2") + "_" + Regex.Replace(wps[i].name, "[^A-Za-z0-9_-]", "");
                    // first person: 1.7 m eye height looking at the next waypoint
                    Vector3 look = i + 1 < wps.Count ? wpGround[Mathf.Min(i + 1, wpGround.Count - 1)] + Vector3.up * 1.7f : g + Vector3.up * 1.7f + fwd * 10f;
                    body.SetActive(false);
                    shots.Add(Shoot(cam, rt, tex, g + Vector3.up * 1.7f, look, Path.Combine(dir, nm + "_first.png"), dir));
                    // third person: 4 m behind, 2 m up, player capsule visible
                    body.SetActive(true); body.transform.position = g + Vector3.up * (CapH * 0.5f); body.transform.rotation = Quaternion.LookRotation(fwd);
                    shots.Add(Shoot(cam, rt, tex, g - fwd * 4f + Vector3.up * 2f, g + Vector3.up * 1.0f, Path.Combine(dir, nm + "_third.png"), dir));
                }
            }
            finally
            {
                UnityEngine.Object.DestroyImmediate(rend.sharedMaterial); UnityEngine.Object.DestroyImmediate(body); UnityEngine.Object.DestroyImmediate(go);
                RenderTexture.active = null; rt.Release(); UnityEngine.Object.DestroyImmediate(rt); UnityEngine.Object.DestroyImmediate(tex);
            }
            return dir;
        }

        static string Shoot(Camera cam, RenderTexture rt, Texture2D tex, Vector3 pos, Vector3 lookAt, string file, string dir)
        {
            cam.transform.position = pos; cam.transform.LookAt(lookAt);
            cam.targetTexture = rt; cam.Render();
            var prev = RenderTexture.active; RenderTexture.active = rt;
            tex.ReadPixels(new Rect(0, 0, rt.width, rt.height), 0, 0); tex.Apply();
            RenderTexture.active = prev; cam.targetTexture = null;
            File.WriteAllBytes(file, tex.EncodeToPNG());
            return Path.GetFileName(file);
        }

        // ================================================================= report
        static string ShortPath(Transform t)
        {
            string n = t.name; if (t.parent != null) { n = t.parent.name + "/" + n; if (t.parent.parent != null) n = t.parent.parent.name + "/" + n; }
            return n;
        }

        static string P(Vector3 v) { return "(" + v.x.ToString("F1") + ", " + v.y.ToString("F1") + ", " + v.z.ToString("F1") + ")"; }

        static string WriteReport(string scene, List<Transform> wps, int samples, float pathLen, List<Piece> pieces, List<Issue> issues, List<Issue> thin, string shotDir, List<string> shots, bool readOnlyOk, string selfTest)
        {
            var sb = new StringBuilder();
            string date = DateTime.Now.ToString("yyyyMMdd");
            sb.AppendLine("# Walk report - " + scene + " (" + date + ")");
            sb.AppendLine();
            sb.AppendLine("Tool: MapTools/Walk Path. Read-only: scene hash and dirty flag unchanged = **" + (readOnlyOk ? "yes" : "NO - check!") + "**.");
            sb.AppendLine("Player: height " + CapH + " m, radius " + CapR + " m, step offset " + StepOff + " m, slope limit " + SlopeMax + " deg, jump " + JumpMax + " m.");
            sb.AppendLine("Path: " + wps.Count + " waypoints, " + pathLen.ToString("F0") + " m, " + samples + " samples (every " + SampleStep + " m; step/slope read at " + FineStep + " m resolution between samples).");
            sb.AppendLine("Structure pieces checked: " + pieces.Count + " (trees, grass, ivy, VFX, lights skipped).");
            sb.AppendLine();
            sb.AppendLine("## Counts");
            sb.AppendLine("| Check | Count |"); sb.AppendLine("|---|---|");
            string[,] rows = {
                { "Path: blocked", "blocked" }, { "Path: step - jump needed", "jump needed" }, { "Path: step - unreachable", "unreachable" },
                { "Path: slope too steep", "slope" }, { "Path: drops (info)", "drop" }, { "Path: no ground (void)", "no ground" },
                { "Structure: floating", "floating" }, { "Structure: overlap > 0.10 m (report only)", "overlap" }, { "Structure: seams 0.02-0.5 m", "seam" } };
            for (int r = 0; r < rows.GetLength(0); r++)
            {
                int n = 0; string key = rows[r, 1];
                foreach (var i in issues) if (i.Kind == key || (key == "slope" && i.Check == "slope")) n++;
                sb.AppendLine("| " + rows[r, 0] + " | " + n + " |");
            }
            sb.AppendLine("| Structure: thinly supported (info) | " + thin.Count + " |");
            sb.AppendLine();
            string[] sections = { "blocked", "step", "slope", "drop", "floating", "overlap", "seam" };
            foreach (var sec in sections)
            {
                var list = issues.FindAll(i => i.Check == sec);
                if (list.Count == 0) continue;
                sb.AppendLine("## " + sec + " (" + list.Count + ")");
                if (sec == "overlap")
                {
                    var byTag = new SortedDictionary<string, int>(StringComparer.Ordinal);
                    foreach (var o in list) { int c; byTag.TryGetValue(o.Tag ?? "?", out c); byTag[o.Tag ?? "?"] = c + 1; }
                    sb.Append("By type: "); foreach (var kv in byTag) sb.Append(kv.Key + " = " + kv.Value + "; "); sb.AppendLine();
                    sb.AppendLine("(corner joints of walls often overlap on purpose.)");
                }
                if (sec == "overlap") list.Sort((x, y) => string.CompareOrdinal(y.Detail.Substring(y.Detail.LastIndexOf("depth")), x.Detail.Substring(x.Detail.LastIndexOf("depth"))));
                int cap = sec == "overlap" || sec == "seam" || sec == "floating" ? 120 : 200;
                for (int i = 0; i < list.Count && i < cap; i++) sb.AppendLine("- " + list[i].Kind + " at " + P(list[i].Pos) + ": " + list[i].Detail);
                if (list.Count > cap) sb.AppendLine("- ... " + (list.Count - cap) + " more not listed");
                sb.AppendLine();
            }
            if (thin.Count > 0)
            {
                sb.AppendLine("## thinly supported - info (" + thin.Count + ")");
                for (int i = 0; i < thin.Count && i < 40; i++) sb.AppendLine("- " + P(thin[i].Pos) + ": " + thin[i].Detail);
                sb.AppendLine();
            }
            sb.AppendLine("## Validator self-test (injected defects, temporary clones)"); sb.AppendLine(selfTest); sb.AppendLine();
            sb.AppendLine("## Waypoints");
            for (int i = 0; i < wps.Count; i++) sb.AppendLine("- " + i.ToString("D2") + " " + wps[i].name + " " + P(wps[i].position));
            sb.AppendLine();
            sb.AppendLine("## Screenshots");
            if (shotDir == null) sb.AppendLine("Not taken.");
            else { sb.AppendLine("Folder: `" + shotDir.Replace('\\', '/') + "`"); foreach (var s in shots) sb.AppendLine("- " + s); }
            string outDir = Path.GetFullPath(cfg.reportDir);
            Directory.CreateDirectory(outDir);
            string file = Path.Combine(outDir, date + "-" + scene + "-walk.md");
            File.WriteAllText(file, sb.ToString());
            return file;
        }

        static string Summary(string scene, List<Issue> issues, int pieces, int samples, float pathLen, string reportFile, bool readOnly)
        {
            var sb = new StringBuilder();
            sb.AppendLine("Walk " + scene + ": path " + pathLen.ToString("F0") + " m, " + samples + " samples, " + pieces + " structure pieces. Read-only: " + readOnly);
            foreach (var k in new[] { "blocked", "jump needed", "unreachable", "drop", "no ground", "floating", "overlap", "seam" })
            { int n = 0; foreach (var i in issues) if (i.Kind == k) n++; sb.AppendLine("  " + k + ": " + n); }
            int sl = 0; foreach (var i in issues) if (i.Check == "slope") sl++; sb.AppendLine("  slope: " + sl);
            sb.AppendLine("report: " + reportFile.Replace('\\', '/'));
            return sb.ToString();
        }

        // ================================================================= validator self-test
        /// <summary>Plants known defects built from cubes, far from the scene, and expects each to be found; controls must stay
        /// clean. Everything is destroyed again.</summary>
        public static string SelfTest()
        {
            cfg = MapToolsConfig.Load();
            var sb = new StringBuilder();
            var rootGo = new GameObject("TempSelfTestRoot");
            var ground = new GameObject("TempSelfTestGround");
            const float Y = 2000f;
            Func<Transform, string, Vector3, Vector3, Transform> box = (parent, nm, centre, size) =>
            {
                var c = GameObject.CreatePrimitive(PrimitiveType.Cube); c.name = nm; c.transform.SetParent(parent, false);
                c.transform.position = centre; c.transform.localScale = size; return c.transform;
            };
            try
            {
                box(ground.transform, "Slab", new Vector3(20f, Y - 0.5f, 0f), new Vector3(80f, 1f, 40f));
                var t = rootGo.transform;
                box(t, "Wall_A", new Vector3(0f, Y + 1.5f, 0f), new Vector3(4f, 3f, 0.6f));
                box(t, "Stone_B", new Vector3(0f, Y + 1f, 0f), new Vector3(0.3f, 0.3f, 0.3f));       // its corners lie inside the wall
                box(t, "Floor_C", new Vector3(10f, Y + 3.1f, 0f), new Vector3(2f, 0.2f, 2f));
                box(t, "Floor_Ctrl", new Vector3(14f, Y + 0.1f, 0f), new Vector3(2f, 0.2f, 2f));
                box(t, "Wall_D1", new Vector3(20f, Y + 1.5f, 0f), new Vector3(2f, 3f, 0.5f));
                box(t, "Wall_D2", new Vector3(22.2f, Y + 1.5f, 0f), new Vector3(2f, 3f, 0.5f));
                box(t, "Wall_E1", new Vector3(30f, Y + 1.5f, 0f), new Vector3(2f, 3f, 0.5f));
                box(t, "Wall_E2", new Vector3(32f, Y + 1.5f, 0f), new Vector3(2f, 3f, 0.5f));
                Physics.SyncTransforms();

                var pieces = CollectPieces(t);
                var list = new List<Issue>(); var thin = new List<Issue>();
                CheckFloating(pieces, list, thin); CheckOverlap(pieces, list); CheckSeams(pieces, list);
                Physics.queriesHitBackfaces = false;
                Func<string, string, string, bool> has = (chk, a, b) => list.Exists(i => i.Check == chk && i.Detail.Contains(a) && (b == null || i.Detail.Contains(b)));
                Action<string, bool> rep = (n, ok) => sb.AppendLine("- " + (ok ? "PASS" : "FAIL") + " " + n);
                rep("stone inside a wall -> overlap found", has("overlap", "Stone_B", "Wall_A"));
                rep("floor 3 m up -> floating found", has("floating", "Floor_C", null));
                rep("control: floor on the ground is not floating", !has("floating", "Floor_Ctrl", null));
                rep("0.20 m gap between two walls -> seam found", has("seam", "Wall_D1", "Wall_D2"));
                rep("control: two touching walls -> no seam", !has("seam", "Wall_E1", "Wall_E2"));
                var blocked = new List<Issue>();
                BlockedCheck(new Vector3(0f, Y, -2f), new Vector3(0f, Y, 2f), blocked);
                rep("path across a wall -> blocked found", blocked.Exists(i => i.Check == "blocked"));
                var open = new List<Issue>();
                BlockedCheck(new Vector3(6f, Y, -2f), new Vector3(6f, Y, 2f), open);
                rep("control: open path is not blocked", open.Count == 0);
            }
            finally { UnityEngine.Object.DestroyImmediate(rootGo); UnityEngine.Object.DestroyImmediate(ground); Physics.SyncTransforms(); }
            return sb.ToString();
        }

        // ================================================================= read-only proof
        static ulong SceneHash(UnityEngine.SceneManagement.Scene scene)
        {
            ulong h = 1469598103934665603UL;
            Action<long> mix = v => { h ^= (ulong)v; h *= 1099511628211UL; };
            foreach (var r in scene.GetRootGameObjects())
                foreach (var t in r.GetComponentsInChildren<Transform>(true))
                {
                    foreach (char ch in t.name) mix(ch);
                    var p = t.position; var q = t.rotation; var s = t.localScale;
                    mix((long)Mathf.Round(p.x * 1000f)); mix((long)Mathf.Round(p.y * 1000f)); mix((long)Mathf.Round(p.z * 1000f));
                    mix((long)Mathf.Round(q.x * 1000f)); mix((long)Mathf.Round(q.y * 1000f)); mix((long)Mathf.Round(q.z * 1000f)); mix((long)Mathf.Round(q.w * 1000f));
                    mix((long)Mathf.Round(s.x * 1000f)); mix((long)Mathf.Round(s.y * 1000f)); mix((long)Mathf.Round(s.z * 1000f));
                    mix(t.gameObject.activeSelf ? 1 : 0);
                }
            return h;
        }
    }
}
