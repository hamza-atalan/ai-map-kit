using System;
using System.Collections.Generic;
using System.IO;
using System.Text;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace MapTools.Editor
{
    /// <summary>
    /// Top-down render of a chosen frame (u right, s away from an anchor object) with a metre grid and optional layout shapes,
    /// so that the user can pick one of several layouts on the same picture. Read-only: it changes no scene object
    /// (the GPU Resident Drawer is off for the render and restored; nothing is saved). Settings: map_tools.json.
    /// </summary>
    public static class FrameOverlay
    {
        public enum Kind { Rect, FillRect, Line }
        public struct Shape { public Kind kind; public float u0, s0, u1, s1; public Color color; public Shape(Kind k, float u0, float s0, float u1, float s1, Color c) { kind = k; this.u0 = u0; this.s0 = s0; this.u1 = u1; this.s1 = s1; color = c; } }
        public class Layout { public string name; public List<Shape> shapes = new List<Shape>(); public Layout(string n) { name = n; } }

        /// <summary>Mapping between frame metres (u, s) and top-down pixels (origin top-left).</summary>
        public struct Map
        {
            public float cu, cs, ppm; public int px;
            public Vector2 ToPixel(float u, float s) { return new Vector2(px / 2f + (u - cu) * ppm, px / 2f + (s - cs) * ppm); }
            public Vector2 ToWorld(float x, float y) { return new Vector2(cu + (x - px / 2f) / ppm, cs + (y - px / 2f) / ppm); }
        }

        public static void Frame(out Vector3 D, out Vector3 u, out Vector3 f, out float axisYaw)
        {
            var c = MapToolsConfig.Load();
            D = c.anchorOffset; var fw = c.anchorForward;
            if (c.anchorName != "")
            {
                var anchor = GameObject.Find(c.anchorName); if (anchor == null) throw new Exception(c.anchorName + " not found");
                D = anchor.transform.TransformPoint(c.anchorOffset); fw = anchor.transform.TransformDirection(c.anchorForward);
            }
            fw.y = 0f; f = fw.normalized; u = new Vector3(-f.z, 0f, f.x); axisYaw = Mathf.Atan2(u.x, u.z) * Mathf.Rad2Deg;
        }

        public static Map MakeMap(float centerU, float centerS, float halfExtent, int px) { return new Map { cu = centerU, cs = centerS, px = px, ppm = px / (2f * halfExtent) }; }

        /// <summary>Pixel -> metres for a user screenshot that is upright in the frame: two reference features with known (u, s) fix scale and offset.
        /// Returns the converter and the relative disagreement between the x and y scale (should be < 0.05 if the points are well chosen).</summary>
        public static Func<Vector2, Vector2> Calibrate(Vector2 px1, Vector2 us1, Vector2 px2, Vector2 us2, out float scaleDisagreement)
        {
            float kx = (us2.x - us1.x) / (px2.x - px1.x), ky = (us2.y - us1.y) / (px2.y - px1.y); scaleDisagreement = Mathf.Abs(Mathf.Abs(kx) - Mathf.Abs(ky)) / Mathf.Max(0.0001f, Mathf.Abs(kx));
            return p => new Vector2(us1.x + (p.x - px1.x) * kx, us1.y + (p.y - px1.y) * ky);
        }

        // ---------------------------------------------------------------- render
        static Texture2D RenderRaw(Map m, float halfExtent)
        {
            Vector3 D, u, f; float ay; Frame(out D, out u, out f, out ay);
            var rp = (UnityEngine.Rendering.Universal.UniversalRenderPipelineAsset)UnityEngine.Rendering.GraphicsSettings.currentRenderPipeline; var old = rp.gpuResidentDrawerMode;
            var go = new GameObject("TempOverlayCam") { hideFlags = HideFlags.HideAndDontSave }; var cam = go.AddComponent<Camera>(); cam.orthographic = true; cam.orthographicSize = halfExtent; cam.nearClipPlane = 0.1f; cam.farClipPlane = 2000f; cam.enabled = false; cam.GetUniversalAdditionalCameraData().renderPostProcessing = true;
            var rt = new RenderTexture(m.px, m.px, 24); var tex = new Texture2D(m.px, m.px, TextureFormat.RGB24, false);
            try
            {
                rp.gpuResidentDrawerMode = UnityEngine.Rendering.GPUResidentDrawerMode.Disabled; var c = D + u * m.cu + f * m.cs;
                cam.transform.position = new Vector3(c.x, D.y + MapToolsConfig.Load().overlayCameraHeight, c.z); cam.transform.rotation = Quaternion.Euler(90f, ay - 90f, 0f);   // screen up = -f (toward the anchor), screen right = +u
                cam.targetTexture = rt; cam.Render(); RenderTexture.active = rt; tex.ReadPixels(new Rect(0, 0, m.px, m.px), 0, 0); tex.Apply(); RenderTexture.active = null; cam.targetTexture = null;
            }
            finally { rp.gpuResidentDrawerMode = old; UnityEngine.Object.DestroyImmediate(go); UnityEngine.Object.DestroyImmediate(rt); }
            return tex;
        }

        // ---------------------------------------------------------------- drawing on a top-down colour buffer
        class Buf
        {
            public Color32[] p; public int w, h; public Buf(Texture2D t) { w = t.width; h = t.height; var src = t.GetPixels32(); p = new Color32[w * h]; for (int y = 0; y < h; y++) Array.Copy(src, (h - 1 - y) * w, p, y * w, w); }   // flip: row 0 = top
            public void Blend(int x, int y, Color c, float a) { if (x < 0 || y < 0 || x >= w || y >= h) return; var o = p[y * w + x]; float k = a * c.a; p[y * w + x] = new Color32((byte)(o.r * (1 - k) + c.r * 255 * k), (byte)(o.g * (1 - k) + c.g * 255 * k), (byte)(o.b * (1 - k) + c.b * 255 * k), 255); }
            public void Line(Vector2 a, Vector2 b, Color c, int thick, float alpha) { int n = Mathf.CeilToInt(Mathf.Max(Mathf.Abs(b.x - a.x), Mathf.Abs(b.y - a.y))) + 1; for (int i = 0; i <= n; i++) { var q = Vector2.Lerp(a, b, n == 0 ? 0f : (float)i / n); for (int dx = -thick / 2; dx <= thick / 2; dx++) for (int dy = -thick / 2; dy <= thick / 2; dy++) Blend(Mathf.RoundToInt(q.x) + dx, Mathf.RoundToInt(q.y) + dy, c, alpha); } }
            public void Fill(Vector2 a, Vector2 b, Color c, float alpha) { int x0 = Mathf.RoundToInt(Mathf.Min(a.x, b.x)), x1 = Mathf.RoundToInt(Mathf.Max(a.x, b.x)), y0 = Mathf.RoundToInt(Mathf.Min(a.y, b.y)), y1 = Mathf.RoundToInt(Mathf.Max(a.y, b.y)); for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) Blend(x, y, c, alpha); }
        }
        static readonly Dictionary<char, string> Font = new Dictionary<char, string> { { '0', "111101101101111" }, { '1', "010110010010111" }, { '2', "111001111100111" }, { '3', "111001111001111" }, { '4', "101101111001001" }, { '5', "111100111001111" }, { '6', "111100111101111" }, { '7', "111001001001001" }, { '8', "111101111101111" }, { '9', "111101111001111" }, { '-', "000000111000000" } };
        static void Text(Buf b, int x, int y, string s, int scale, Color c) { foreach (char ch in s) { string g; if (Font.TryGetValue(ch, out g)) for (int i = 0; i < 15; i++) if (g[i] == '1') b.Fill(new Vector2(x + (i % 3) * scale, y + (i / 3) * scale), new Vector2(x + (i % 3) * scale + scale - 1, y + (i / 3) * scale + scale - 1), c, 1f); x += 4 * scale; } }

        static void DrawGrid(Buf b, Map m)
        {
            var lo = m.ToWorld(0, 0); var hi = m.ToWorld(m.px, m.px);
            int step = hi.x - lo.x <= 30f ? 1 : 10, bold = step * 5, label = step == 1 ? 5 : 20;      // metre grid for rooms, 10 m for maps
            for (int U = Mathf.CeilToInt(lo.x / step) * step; U <= hi.x; U += step) { var a = m.ToPixel(U, lo.y); var c = m.ToPixel(U, hi.y); b.Line(a, c, Color.white, U % bold == 0 ? 2 : 1, U % bold == 0 ? 0.55f : 0.22f); if (U % label == 0) Text(b, Mathf.RoundToInt(a.x) + 2, 3, U.ToString(), 2, Color.yellow); }
            for (int S = Mathf.CeilToInt(lo.y / step) * step; S <= hi.y; S += step) { var a = m.ToPixel(lo.x, S); var c = m.ToPixel(hi.x, S); b.Line(a, c, Color.white, S % bold == 0 ? 2 : 1, S % bold == 0 ? 0.55f : 0.22f); if (S % label == 0) Text(b, 3, Mathf.RoundToInt(a.y) + 2, S.ToString(), 2, Color.yellow); }
        }
        static void DrawLayout(Buf b, Map m, Layout l)
        {
            foreach (var s in l.shapes) { var a = m.ToPixel(s.u0, s.s0); var c = m.ToPixel(s.u1, s.s1);
                if (s.kind == Kind.FillRect) b.Fill(a, c, s.color, 0.28f);
                else if (s.kind == Kind.Rect) { b.Line(a, new Vector2(c.x, a.y), s.color, 3, 1f); b.Line(new Vector2(c.x, a.y), c, s.color, 3, 1f); b.Line(c, new Vector2(a.x, c.y), s.color, 3, 1f); b.Line(new Vector2(a.x, c.y), a, s.color, 3, 1f); }
                else b.Line(a, c, s.color, 3, 1f); }
        }

        // ---------------------------------------------------------------- public entry
        /// <summary>Renders the frame with grid; each layout is drawn on its own copy, panels side by side (panel number 1, 2, ... top-right). The file goes under reportDir only.</summary>
        public static string Render(string relPath, float centerU, float centerS, float halfExtent, int px, List<Layout> layouts)
        {
            var dir = Path.GetFullPath(MapToolsConfig.Load().reportDir) + Path.DirectorySeparatorChar;
            if (relPath == null || !Path.GetFullPath(relPath).StartsWith(dir, StringComparison.OrdinalIgnoreCase)) return "refused: output must be under reportDir";
            var m = MakeMap(centerU, centerS, halfExtent, px); var raw = RenderRaw(m, halfExtent); var panels = new List<Buf>(); int n = Mathf.Max(1, layouts == null ? 0 : layouts.Count); var sb = new StringBuilder();
            for (int i = 0; i < n; i++) { var b = new Buf(raw); DrawGrid(b, m); if (layouts != null && layouts.Count > 0) { DrawLayout(b, m, layouts[i]); Text(b, px - 40, 4, (i + 1).ToString(), 5, Color.white); sb.AppendLine("panel " + (i + 1) + " = " + layouts[i].name + " (" + layouts[i].shapes.Count + " shapes)"); } panels.Add(b); }
            int gap = 12, W = n * px + (n - 1) * gap; var outTex = new Texture2D(W, px, TextureFormat.RGB24, false); var line = new Color32[W]; var rowBuf = new Color32[W];
            for (int y = 0; y < px; y++) { for (int x = 0; x < W; x++) rowBuf[x] = new Color32(20, 20, 20, 255); for (int i = 0; i < n; i++) Array.Copy(panels[i].p, y * px, rowBuf, i * (px + gap), px); outTex.SetPixels32(0, px - 1 - y, W, 1, rowBuf); }
            outTex.Apply(); var full = Path.GetFullPath(relPath); Directory.CreateDirectory(Path.GetDirectoryName(full)); File.WriteAllBytes(full, outTex.EncodeToPNG());
            UnityEngine.Object.DestroyImmediate(raw); UnityEngine.Object.DestroyImmediate(outTex);
            sb.Insert(0, "wrote " + relPath + " (" + W + "x" + px + ", " + m.ppm.ToString("F2") + " px/m, centre u " + centerU + " s " + centerS + ")\n"); return sb.ToString();
        }

        [MenuItem("MapTools/Frame overlay (grid)")]
        public static void MenuRun()
        {
            var c = MapToolsConfig.Load();
            Debug.Log(Render(Path.Combine(c.reportDir, "overlay_" + DateTime.Now.ToString("yyyyMMdd-HHmm") + ".png"), c.overlayU, c.overlayS, c.overlayHalf, c.overlayPixels, null));
        }

        // ---------------------------------------------------------------- self test with fault injection
        /// <summary>1) pixel<->metre round trip; 2) a temporary red cube at a known (u, s) must appear in the render where the mapping says;
        /// 3) fault injection: the same check with a mirrored mapping must fail. The cube is removed in finally.</summary>
        public static string SelfTest()
        {
            var cfg = MapToolsConfig.Load(); var sb = new StringBuilder(); float cu = cfg.overlayU, cs = cfg.overlayS, half = cfg.overlayHalf; var m = MakeMap(cu, cs, half, 800);
            var rt = m.ToWorld(m.ToPixel(23.5f, 41.25f).x, m.ToPixel(23.5f, 41.25f).y); sb.AppendLine((Mathf.Abs(rt.x - 23.5f) < 0.01f && Mathf.Abs(rt.y - 41.25f) < 0.01f ? "OK  " : "BAD ") + "round trip (23.5, 41.25) -> (" + rt.x.ToString("F2") + ", " + rt.y.ToString("F2") + ")");
            float dis; var conv = Calibrate(new Vector2(100, 50), new Vector2(-30, 10), new Vector2(500, 450), new Vector2(30, 70), out dis); var q = conv(new Vector2(300, 250)); sb.AppendLine((Mathf.Abs(q.x) < 0.01f && Mathf.Abs(q.y - 40f) < 0.01f && dis < 0.05f ? "OK  " : "BAD ") + "calibration midpoint -> (" + q.x.ToString("F2") + ", " + q.y.ToString("F2") + "), scale disagreement " + dis.ToString("F3"));
            Vector3 D, u, f; float ay; Frame(out D, out u, out f, out ay); var baseTex = RenderRaw(m, half); GameObject cube = null; Material mat = null; Texture2D withTex = null;
            try
            {
                float U = cu + half * 0.3f, S = cs - half * 0.2f; var w = D + u * U + f * S; var terr = Terrain.activeTerrain; float gy = terr ? terr.SampleHeight(w) + terr.transform.position.y : w.y;
                cube = GameObject.CreatePrimitive(PrimitiveType.Cube); cube.name = "TempOverlayMarker"; cube.transform.position = new Vector3(w.x, gy + half / 36f, w.z); cube.transform.rotation = Quaternion.Euler(0f, ay, 0f); cube.transform.localScale = new Vector3(half / 14f, half / 18f, half / 14f);
                mat = new Material(Shader.Find("Universal Render Pipeline/Unlit")); mat.SetColor("_BaseColor", Color.red); cube.GetComponent<Renderer>().sharedMaterial = mat;
                withTex = RenderRaw(m, half); var a = baseTex.GetPixels32(); var b = withTex.GetPixels32(); double sx = 0, sy = 0; int cnt = 0;
                for (int i = 0; i < a.Length; i++) { int d = Mathf.Abs(a[i].r - b[i].r) + Mathf.Abs(a[i].g - b[i].g) + Mathf.Abs(a[i].b - b[i].b); if (d > 120) { sx += i % m.px; sy += m.px - 1 - i / m.px; cnt++; } }
                if (cnt < 20) { sb.AppendLine("BAD marker not found in the render (" + cnt + " changed pixels)"); }
                else { var meas = new Vector2((float)(sx / cnt), (float)(sy / cnt)); var exp = m.ToPixel(U, S); float err = Vector2.Distance(meas, exp); var mir = m.ToPixel(2f * cu - U, S); float errMirror = Vector2.Distance(meas, mir);
                    sb.AppendLine((err <= 3f ? "OK  " : "BAD ") + "marker: measured pixel " + meas.ToString("F1") + " expected " + exp.ToString("F1") + " error " + err.ToString("F1") + " px (" + (err / m.ppm).ToString("F2") + " m)");
                    sb.AppendLine((errMirror > 50f ? "OK  " : "BAD ") + "fault injection: with a mirrored u axis the error would be " + errMirror.ToString("F0") + " px (must be > 50, so a wrong axis is caught)"); }
            }
            finally { if (cube != null) UnityEngine.Object.DestroyImmediate(cube); if (mat != null) UnityEngine.Object.DestroyImmediate(mat); UnityEngine.Object.DestroyImmediate(baseTex); if (withTex != null) UnityEngine.Object.DestroyImmediate(withTex); }
            sb.AppendLine("marker removed: " + (GameObject.Find("TempOverlayMarker") == null)); return sb.ToString();
        }
    }
}
