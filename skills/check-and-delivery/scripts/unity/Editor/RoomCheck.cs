using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

// Holes / turned faces, walking, invisible walls. Each check first proves itself prefix a planted fault.
// Batch: -executeMethod RoomCheck.Run   Settings: room_check.json (RoomConfig.cs)
public static class RoomCheck
{
    static StringBuilder report;
    static RoomConfig cfg;
    static void Log(string s) { report.AppendLine(s); Debug.Log("ROOM " + s); }

    [MenuItem("RoomCheck/Run checks")]
    public static void Run()
    {
        cfg = RoomConfig.Load();
        report = new StringBuilder();
        EditorSceneManager.OpenScene(cfg.scene);
        var player = Object.FindFirstObjectByType<CharacterController>();
        player.gameObject.SetActive(false);
        Physics.SyncTransforms();
        var reached = Walking();
        Barriers();
        Holes(reached);
        var folder = Path.GetDirectoryName(cfg.report);
        if (!string.IsNullOrEmpty(folder)) Directory.CreateDirectory(folder);
        File.WriteAllText(cfg.report, report.ToString());
        EditorSceneManager.OpenScene(cfg.scene);
    }

    // ---------------------------------------------------------------- walking
    class Walk { public Dictionary<Vector2Int, float> y = new(); public Dictionary<Vector2Int, List<Vector2Int>> back = new(); }

    static Walk Explore()
    {
        Physics.SyncTransforms();
        var go = new GameObject("probe");
        var c = go.AddComponent<CharacterController>();
        c.radius = cfg.radius; c.height = cfg.height; c.center = new Vector3(0, cfg.height / 2, 0); c.stepOffset = cfg.stepOffset; c.skinWidth = 0.03f;
        var g = new Walk();
        Vector2Int Node(float x, float z) => new(Mathf.RoundToInt(x / cfg.cell), Mathf.RoundToInt(z / cfg.cell));
        var start = Node(cfg.start.x, cfg.start.y);
        g.y[start] = cfg.startY;
        var queue = new Queue<Vector2Int>(); queue.Enqueue(start);
        var directions = new[] { Vector2Int.up, Vector2Int.down, Vector2Int.left, Vector2Int.right };
        while (queue.Count > 0 && g.y.Count < 6000)
        {
            var a = queue.Dequeue();
            foreach (var d in directions)
            {
                var b = a + d;
                c.enabled = false; go.transform.position = new Vector3(a.x * cfg.cell, g.y[a], a.y * cfg.cell); c.enabled = true;
                var target = new Vector2(b.x * cfg.cell, b.y * cfg.cell);
                for (int i = 0; i < 12; i++)
                {
                    var p = go.transform.position;
                    var v = new Vector3(target.x - p.x, 0, target.y - p.z);
                    if (v.magnitude < 0.02f) break;
                    v = Vector3.ClampMagnitude(v, 0.05f); v.y = -0.08f;
                    c.Move(v);
                }
                for (int i = 0; i < 4; i++) c.Move(Vector3.down * 0.1f);
                var end = go.transform.position;
                if ((new Vector2(end.x, end.z) - target).magnitude > 0.08f || end.y < cfg.minY || end.y > cfg.maxY) continue;
                if (!g.back.ContainsKey(b)) g.back[b] = new List<Vector2Int>();
                g.back[b].Add(a);
                if (!g.y.ContainsKey(b) && cfg.limit.Has(b.x * cfg.cell, b.y * cfg.cell)) { g.y[b] = end.y; queue.Enqueue(b); }
            }
        }
        Object.DestroyImmediate(go);
        return g;
    }

    static List<string> Unreached(Walk g) =>
        cfg.targets.Where(h => !g.y.Keys.Any(k => (new Vector2(k.x * cfg.cell, k.y * cfg.cell) - new Vector2(h.x, h.z)).magnitude < 0.3f)).Select(h => h.name).ToList();

    static List<Vector3> Walking()
    {
        var obstacle = new GameObject("planted_obstacle");
        obstacle.transform.position = cfg.plug;
        obstacle.AddComponent<BoxCollider>().size = cfg.plugSize;
        var s = Unreached(Explore());
        Object.DestroyImmediate(obstacle);
        Log("walk self test (obstacle planted): " + (s.Contains(cfg.plugTarget) ? "PASSED (caught)" : "FAILED"));

        var g = Explore();
        var u = Unreached(g);
        Log($"walk: {g.y.Count} points ({g.y.Count * cfg.cell * cfg.cell:0.0} m2), unreachable targets {u.Count}/{cfg.targets.Length} {string.Join(", ", u)}");
        var outside = g.y.Keys.Count(k => { float x = k.x * cfg.cell, z = k.y * cfg.cell; return !cfg.inside.Any(r => r.Has(x, z)); });
        var top = g.y.OrderByDescending(k => k.Value).First().Key; Log($"highest place ({top.x * cfg.cell:0.0},{top.y * cfg.cell:0.0})");
        Log($"got out: {outside} points; highest foot {g.y.Values.Max():0.00} m, lowest {g.y.Values.Min():0.00} m");
        // way back: a point with no path to the start is a trap
        var start = new Vector2Int(Mathf.RoundToInt(cfg.start.x / cfg.cell), Mathf.RoundToInt(cfg.start.y / cfg.cell));
        var seen = new HashSet<Vector2Int> { start };
        var q = new Queue<Vector2Int>(); q.Enqueue(start);
        while (q.Count > 0)
            if (g.back.TryGetValue(q.Dequeue(), out var l))
                foreach (var a in l) if (seen.Add(a)) q.Enqueue(a);
        var traps = g.y.Keys.Where(k => !seen.Contains(k)).ToList();
        Log($"traps (no way back): {traps.Count} points " + string.Join(" ", traps.Take(8).Select(k => $"({k.x * cfg.cell:0.0},{k.y * cfg.cell:0.0})")));
        return g.y.Select(k => new Vector3(k.Key.x * cfg.cell, k.Value, k.Key.y * cfg.cell)).ToList();
    }

    // ---------------------------------------------------------------- invisible barriers
    static List<string> InvisibleBarriers()
    {
        var o = new List<string>();
        var rs = Object.FindObjectsByType<MeshRenderer>(FindObjectsSortMode.None);
        foreach (var c in Object.FindObjectsByType<Collider>(FindObjectsSortMode.None))
        {
            if (c is CharacterController) continue;
            var r = c.GetComponent<MeshRenderer>();
            if (r != null)
            {
                if (c is MeshCollider mc && mc.sharedMesh != c.GetComponent<MeshFilter>().sharedMesh) o.Add(c.name);
                continue;
            }
            // separate collider box: parts of the same name must fill it
            var prefix = c.name.Replace(cfg.colliderSuffix, "_");
            var p = rs.Where(x => x.name.StartsWith(prefix)).ToList();
            if (p.Count == 0) { o.Add(c.name); continue; }
            var b = p[0].bounds; foreach (var x in p) b.Encapsulate(x.bounds);
            var cb = c.bounds;
            if ((cb.min - b.min).x < -0.06f || (cb.min - b.min).z < -0.06f || (b.max - cb.max).x < -0.06f || (b.max - cb.max).z < -0.06f || (b.max - cb.max).y < -0.06f) o.Add(c.name);
        }
        return o;
    }

    static void Barriers()
    {
        var e = new GameObject("planted_invisible");
        e.transform.position = new Vector3(2, 1, 2);
        e.AddComponent<BoxCollider>();
        Physics.SyncTransforms();
        var s = InvisibleBarriers();
        Object.DestroyImmediate(e);
        Physics.SyncTransforms();
        Log("invisible barrier self test: " + (s.Contains("planted_invisible") ? "PASSED (caught)" : "FAILED"));
        var k = InvisibleBarriers();
        Log($"invisible barriers: {k.Count} {string.Join(", ", k.Take(8))}");
    }

    // ---------------------------------------------------------------- holes and turned faces
    static (int open, int turned, List<string> places) Sweep(List<Vector3> eyes, int rays)
    {
        var temp = new List<GameObject>();
        foreach (var mf in Object.FindObjectsByType<MeshFilter>(FindObjectsSortMode.None))
        {
            var mr = mf.GetComponent<MeshRenderer>();
            if (mr == null || !mr.enabled || cfg.skipShaders.Contains(mr.sharedMaterial.shader.name)) continue;
            var g = new GameObject(mf.name) { layer = 30 };
            g.transform.SetPositionAndRotation(mf.transform.position, mf.transform.rotation);
            g.AddComponent<MeshCollider>().sharedMesh = mf.sharedMesh;
            temp.Add(g);
        }
        Physics.SyncTransforms();
        var before = Physics.queriesHitBackfaces; Physics.queriesHitBackfaces = true;
        var cache = new Dictionary<Mesh, (Vector3[] v, int[] t)>();
        int open = 0, turned = 0; var places = new List<string>();
        foreach (var eye in eyes)
            for (int i = 0; i < rays; i++)
            {
                float y = 1 - 2 * (i + 0.5f) / rays, rr = Mathf.Sqrt(1 - y * y), a = i * 2.39996323f;
                var d = new Vector3(rr * Mathf.Cos(a), y, rr * Mathf.Sin(a));
                if (!Physics.Raycast(eye, d, out var h, 40, 1 << 30)) { open++; if (places.Count < 6) places.Add($"open eye {eye} direction {d}"); continue; }
                var m = ((MeshCollider)h.collider).sharedMesh;
                if (!cache.TryGetValue(m, out var md)) cache[m] = md = (m.vertices, m.triangles);
                int t = h.triangleIndex * 3;
                var n = Vector3.Cross(md.v[md.t[t + 1]] - md.v[md.t[t]], md.v[md.t[t + 2]] - md.v[md.t[t]]);
                if (Vector3.Dot(h.collider.transform.TransformDirection(n), d) > 0) { turned++; if (places.Count < 12) places.Add($"turned {h.collider.name} {h.point}"); }
            }
        Physics.queriesHitBackfaces = before;
        foreach (var g in temp) Object.DestroyImmediate(g);
        return (open, turned, places);
    }

    static void Holes(List<Vector3> reached)
    {
        var eyes = reached.Where((p, i) => i % 17 == 0).Select(p => p + Vector3.up * cfg.eye).ToList();
        var r = Object.FindObjectsByType<MeshRenderer>(FindObjectsSortMode.None).First(x => x.name == cfg.ceiling);
        r.enabled = false;
        var s = Sweep(eyes.Take(5).ToList(), 600);
        r.enabled = true;
        Log("hole self test (ceiling removed): " + (s.open > 50 ? "PASSED (caught " + s.open + ")" : "FAILED"));
        var q = GameObject.CreatePrimitive(PrimitiveType.Quad);   // quad with its back to the eye
        q.transform.position = eyes[0] + Vector3.forward * 0.5f;
        q.transform.rotation = Quaternion.Euler(0, 180, 0);
        var s2 = Sweep(eyes.Take(1).ToList(), 600);
        Object.DestroyImmediate(q);
        Log("turned face self test: " + (s2.turned > 3 ? "PASSED (caught " + s2.turned + ")" : "FAILED"));
        var k = Sweep(eyes, 1500);
        Log($"holes/turned: {eyes.Count} eyes x 1500 rays; open {k.open}, turned faces {k.turned}");
        foreach (var y in k.places) Log("   " + y);
    }
}
