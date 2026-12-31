using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using Unity.Profiling;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace MapTools
{
    /// <summary>
    /// FPS laboratory (URP). Switches pipeline settings at run time on instantiated copies of the pipeline asset and renderer
    /// data, measures fixed viewpoints and writes one CSV line per sample. The original assets are never touched; the quality
    /// level's pipeline is put back when this object goes away.
    /// In a player build it starts only with "-fpslab places.json -fpsout result.csv".
    /// </summary>
    public class FpsLab : MonoBehaviour
    {
        [Serializable] public class Place { public string name; public Vector3 eye, target; public bool picture; }

        [Serializable]
        public class Config
        {
            public List<Place> places = new List<Place>();
            public List<string> variants = new List<string>();
            public float warmUp = 10f, settle = 3f;
            public int frames = 600, repeats = 3;
            public bool pictures = true, measure = true, walk;
            public string output, pictureDir;
        }

        static readonly string[] Passes = { "DrawDepthNormalPrepass", "Draw Main Light Shadowmap", "DrawOpaqueObjects", "SSAO", "CopyDepth" };
        static readonly string[] Counters = { "SRP Batcher Draw Calls Count", "Standard Draw Calls Count",
            "Standard Instanced Draw Calls Count", "BRG Draw Calls Count", "BRG Indirect Draw Calls Count", "SetPass Calls Count", "Triangles Count" };
        public const string DrawerCategory = "GPU Resident Drawer";

        public static string Status = "idle";

        Config config;
        Camera cam;
        RenderTexture target;
        RenderPipelineAsset originalPipeline;
        UniversalRenderPipelineAsset source;
        float baseShadowDistance;
        readonly List<UnityEngine.Object> copies = new List<UnityEngine.Object>();
        readonly List<Camera> others = new List<Camera>();
        GameObject player;
        int vSync, cap;
        bool background, crossFade, restored;
        readonly List<LODGroup> animated = new List<LODGroup>();   // for the extra switch "noAnimFade"

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void FromCommandLine()
        {
            var args = Environment.GetCommandLineArgs();
            int i = Array.IndexOf(args, "-fpslab");
            if (Application.isEditor || i < 0) return;
            var config = JsonUtility.FromJson<Config>(File.ReadAllText(args[i + 1]));
            config.output = args[Array.IndexOf(args, "-fpsout") + 1];
            Begin(config).quitWhenDone = true;
        }

        bool quitWhenDone;

        public static FpsLab Begin(Config config)
        {
            var lab = new GameObject("TempFpsLab").AddComponent<FpsLab>();
            lab.config = config;
            lab.StartCoroutine(lab.Run());
            return lab;
        }

        // ================================================================= set up and put back
        IEnumerator Run()
        {
            Status = "starting";
            yield return null;                                     // the scene's own components have run
            vSync = QualitySettings.vSyncCount; cap = Application.targetFrameRate;
            background = Application.runInBackground; crossFade = QualitySettings.enableLODCrossFade;
            QualitySettings.vSyncCount = 0;
            Application.targetFrameRate = -1;
            Application.runInBackground = true;

            animated.AddRange(FindObjectsByType<LODGroup>(FindObjectsInactive.Exclude).Where(l => l.animateCrossFading));
            originalPipeline = QualitySettings.renderPipeline;
            source = (UniversalRenderPipelineAsset)GraphicsSettings.currentRenderPipeline;
            baseShadowDistance = source.shadowDistance;            // as the project has set it

            target = new RenderTexture(1920, 1080, 24);
            var main = Camera.main;
            cam = new GameObject("TempLabCamera").AddComponent<Camera>();
            if (main != null) cam.CopyFrom(main);
            cam.targetTexture = target;
            cam.fieldOfView = 60f;
            cam.GetUniversalAdditionalCameraData().renderPostProcessing = true;
            others.AddRange(FindObjectsByType<Camera>(FindObjectsInactive.Exclude).Where(c => c != cam && c.enabled));
            foreach (var c in others) c.enabled = false;
            player = GameObject.Find("PreviewPlayer");
            if (player != null) player.SetActive(false);

            var lines = new StringBuilder();
            lines.AppendLine("# " + SystemInfo.graphicsDeviceName + "; " + SystemInfo.processorType.Trim() + "; " + SystemInfo.graphicsDeviceType
                             + "; threading " + SystemInfo.renderingThreadingMode + "; " + (Application.isEditor ? "editor Play mode" : "development build"));
            lines.AppendLine("place,variant,state,repeat,frame_ms,cpu_ms,render_ms,gpu_ms," + string.Join(",", Passes.Select(p => "gpu " + p))
                             + "," + string.Join(",", Counters) + ",worst1_ms,video_mb");
            File.WriteAllText(config.output, lines.ToString());

            if (config.pictures) yield return Pictures();
            if (config.measure) yield return Measure();

            Restore();
            Status = "done";
            if (quitWhenDone) Application.Quit();
            Destroy(gameObject);
        }

        void OnDisable() => Restore();

        void Restore()
        {
            if (restored || source == null) return;
            restored = true;
            Time.timeScale = 1f;
            QualitySettings.renderPipeline = originalPipeline;
            QualitySettings.vSyncCount = vSync;
            Application.targetFrameRate = cap;
            Application.runInBackground = background;
            QualitySettings.enableLODCrossFade = crossFade;
            foreach (var l in animated) if (l != null) l.animateCrossFading = true;
            foreach (var c in others) if (c != null) c.enabled = true;
            if (player != null) player.SetActive(true);
            if (cam != null) Destroy(cam.gameObject);
            if (target != null) target.Release();
            foreach (var o in copies) if (o != null) Destroy(o);
            copies.Clear();
        }

        // ================================================================= switches
        const BindingFlags Any = BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public;

        /// <summary>A fresh copy of the pipeline with the named switches ('+' joins several), made current.</summary>
        void Apply(string variant)
        {
            var urp = Instantiate(source);
            var list = typeof(UniversalRenderPipelineAsset).GetField("m_RendererDataList", Any);
            var datas = (ScriptableRendererData[])list.GetValue(source);
            var data = (UniversalRendererData)Instantiate(datas[0]);
            for (int i = 0; i < data.rendererFeatures.Count; i++)
            {
                var feature = Instantiate(data.rendererFeatures[i]);
                feature.name = data.rendererFeatures[i].name;
                data.rendererFeatures[i] = feature;
                copies.Add(feature);
            }
            var mine = (ScriptableRendererData[])datas.Clone();
            mine[0] = data;
            list.SetValue(urp, mine);
            copies.Add(urp); copies.Add(data);
            urp.name = "TempURP";
            urp.shadowDistance = baseShadowDistance;

            // before the pipeline is made: the drawer decides at registration which LOD groups it takes
            bool animate = !variant.Split('+').Contains("noAnimFade");
            foreach (var l in animated) if (l != null) l.animateCrossFading = animate;

            foreach (var part in variant.Split('+'))
            {
                if (part == "base") continue;
                var kv = part.Split('=');
                float v = kv.Length > 1 ? float.Parse(kv[1], CultureInfo.InvariantCulture) : 0f;
                switch (kv[0])
                {
                    case "priming": data.depthPrimingMode = DepthPrimingMode.Auto; break;
                    case "aoDepth": Ssao(data, "Source", 0); Ssao(data, "AfterOpaque", true); break;
                    case "aoHalf": Ssao(data, "Downsample", true); break;
                    case "noOpaqueTex": urp.supportsCameraOpaqueTexture = false; break;
                    case "smallMesh": urp.smallMeshScreenPercentage = v; break;
                    case "shadowSmallMesh": urp.shadowSmallMeshScreenPercentages = new Vector4(0f, 0.25f, 0.5f, 1f); break;
                    case "shadow": urp.shadowDistance = v; break;
                    case "cascades": urp.shadowCascadeCount = (int)v; break;
                    case "occlusion": urp.gpuResidentDrawerEnableOcclusionCullingInCameras = true; break;
                    case "noDrawer": urp.gpuResidentDrawerMode = GPUResidentDrawerMode.Disabled; break;
                    case "noAnimFade": break;
                    default: throw new ArgumentException("unknown switch " + part);
                }
            }
            QualitySettings.renderPipeline = urp;
        }

        static void Ssao(UniversalRendererData data, string field, object value)
        {
            var feature = data.rendererFeatures.First(f => f.GetType().Name == "ScreenSpaceAmbientOcclusion");
            var settings = feature.GetType().GetField("m_Settings", Any).GetValue(feature);
            var f2 = settings.GetType().GetField(field, Any);
            f2.SetValue(settings, f2.FieldType.IsEnum ? Enum.ToObject(f2.FieldType, value) : value);
            feature.Create();
        }

        void Look(Place p, float phase = 0f)
        {
            cam.transform.position = p.eye;
            cam.transform.LookAt(p.target);
            if (phase <= 0f) return;
            float s = Mathf.Sin(phase * 2f * Mathf.PI);
            var ahead = Vector3.ProjectOnPlane(cam.transform.forward, Vector3.up).normalized;
            cam.transform.position += ahead * (4f * Mathf.Abs(s));
            cam.transform.Rotate(0f, 25f * s, 0f, Space.World);
        }

        // ================================================================= pictures
        Color32[] Grab()
        {
            var read = new Texture2D(target.width, target.height, TextureFormat.RGB24, false);
            var old = RenderTexture.active;
            RenderTexture.active = target;
            read.ReadPixels(new Rect(0, 0, target.width, target.height), 0, 0);
            read.Apply();
            RenderTexture.active = old;
            var pixels = read.GetPixels32();
            if (grabFile != null) File.WriteAllBytes(grabFile, read.EncodeToPNG());
            grabFile = null;
            Destroy(read);
            return pixels;
        }

        string grabFile;

        /// <summary>Time stands still, so that wind, fire and cross-fades cannot make two pictures differ. "base" is taken
        /// twice: its second picture gives the noise floor.</summary>
        IEnumerator Pictures()
        {
            var lines = new StringBuilder("place,variant,mean,max,changed_percent\n");
            QualitySettings.enableLODCrossFade = false;
            Apply("base");
            Look(config.places[0]);
            float until = Time.realtimeSinceStartup + config.warmUp;
            while (Time.realtimeSinceStartup < until) yield return null;
            Time.timeScale = 0f;
            foreach (var place in config.places)
            {
                Status = "pictures " + place.name;
                Color32[] off = null;
                Look(place);
                foreach (var variant in new[] { "base", "base" }.Concat(config.variants))
                {
                    Apply(variant);
                    for (int i = 0; i < 40; i++) yield return null;
                    yield return new WaitForEndOfFrame();
                    bool save = place.picture && !string.IsNullOrEmpty(config.pictureDir);
                    if (save) grabFile = Path.Combine(config.pictureDir, place.name + "__" + variant + ".png");
                    var now = Grab();
                    if (off == null) { off = now; continue; }
                    long sum = 0; int max = 0, changed = 0;
                    for (int i = 0; i < now.Length; i++)
                    {
                        int r = Math.Abs(now[i].r - off[i].r), g = Math.Abs(now[i].g - off[i].g), b = Math.Abs(now[i].b - off[i].b);
                        int m = Math.Max(r, Math.Max(g, b));
                        sum += r + g + b; if (m > max) max = m; if (m > 8) changed++;
                    }
                    lines.AppendLine(string.Format(CultureInfo.InvariantCulture, "{0},{1},{2:F3},{3},{4:F3}",
                        place.name, variant, sum / (3.0 * now.Length), max, 100.0 * changed / now.Length));
                    File.WriteAllText(config.output + ".pictures.csv", lines.ToString());
                }
            }
            Time.timeScale = 1f;
            QualitySettings.enableLODCrossFade = crossFade;
        }

        // ================================================================= measuring
        static float Median(List<double> v)
        {
            if (v.Count == 0) return -1f;
            v.Sort();
            return (float)(v.Count % 2 == 1 ? v[v.Count / 2] : 0.5 * (v[v.Count / 2 - 1] + v[v.Count / 2]));
        }

        IEnumerator Measure()
        {
            foreach (var place in config.places)
            {
                Apply("base");
                Look(place);
                Status = "warm up " + place.name;
                float until = Time.realtimeSinceStartup + config.warmUp;
                while (Time.realtimeSinceStartup < until) yield return null;
                yield return Coverage(place);
                if (config.variants.Count == 0)
                    for (int r = 0; r < config.repeats; r++) yield return Sample(place, "base", "off", r);
                foreach (var variant in config.variants)
                    for (int r = 0; r < config.repeats; r++)
                    {
                        yield return Sample(place, variant, "off", r);
                        yield return Sample(place, variant, "on", r);
                    }
            }
        }

        /// <summary>What the GPU Resident Drawer takes and why it leaves renderers out (its own profiler counters).</summary>
        IEnumerator Coverage(Place place)
        {
            var names = new[] { "GRD Renderers", "Excluded Renderers", "Coverage %", "Total Instances", "Visible Instances",
                "GPU Occlusion Culled", "Small Mesh Culled" }.Concat(new[] { "LOD Animate CrossFading", "Custom MaterialPropertyBlock",
                "Render Callback", "Non-Standard Sort Key", "Proxy Volume Probe", "Blend Probes With Anchor", "Enlighten Vertex Stream",
                "Missing DOTS Instancing", "Null Material", "Too Many Submeshes", "Missing Mesh", "GPU Driven Disabled",
                "Animation Visibility", "TextMesh Component", "Inactive Or Disabled" }.Select(n => "Excl: " + n)).ToArray();
            bool profiler = UnityEngine.Profiling.Profiler.enabled;
            UnityEngine.Profiling.Profiler.enabled = true;
            var category = new ProfilerCategory(DrawerCategory);
            UnityEngine.Profiling.Profiler.SetCategoryEnabled(category, true);   // the counters are written only then
            var recorders = names.Select(n => ProfilerRecorder.StartNew(category, n, 1)).ToArray();
            Apply("base");                                         // renderers register again, with the counters listening
            Look(place);
            for (int i = 0; i < 90; i++) yield return null;
            var text = new StringBuilder(place.name);
            for (int i = 0; i < names.Length; i++)
            {
                double value = !recorders[i].Valid ? -1 : names[i] == "Coverage %" ? recorders[i].LastValueAsDouble : recorders[i].LastValue;
                text.Append(string.Format(CultureInfo.InvariantCulture, ";{0}={1:0.##}", names[i], value));
                recorders[i].Dispose();
            }
            UnityEngine.Profiling.Profiler.enabled = profiler;
            File.AppendAllText(config.output + ".drawer.txt", text + "\n");
        }

        IEnumerator Sample(Place place, string variant, string state, int repeat)
        {
            Status = place.name + " " + variant + " " + state + " " + repeat;
            Apply(state == "on" ? variant : "base");
            Look(place);
            float until = Time.realtimeSinceStartup + config.settle;
            while (Time.realtimeSinceStartup < until) yield return null;

            var main = ProfilerRecorder.StartNew(ProfilerCategory.Internal, "Main Thread", 1);
            var render = ProfilerRecorder.StartNew(ProfilerCategory.Internal, "Render Thread", 1);
            var passes = Passes.Select(p => ProfilerRecorder.StartNew(ProfilerCategory.Render, p, 1,
                ProfilerRecorderOptions.Default | ProfilerRecorderOptions.GpuRecorder)).ToArray();
            var counters = Counters.Select(c => ProfilerRecorder.StartNew(ProfilerCategory.Render, c, 1)).ToArray();
            var video = ProfilerRecorder.StartNew(ProfilerCategory.Memory, "Gfx Used Memory", 1);

            var timing = new FrameTiming[1];
            var frame = new List<double>(); var cpu = new List<double>(); var rt = new List<double>(); var gpu = new List<double>();
            var pass = Passes.Select(_ => new List<double>()).ToArray();
            var count = new double[Counters.Length];
            for (int i = 0; i < config.frames; i++)
            {
                if (config.walk) Look(place, (i + 1f) / config.frames);
                FrameTimingManager.CaptureFrameTimings();
                yield return null;
                frame.Add(Time.unscaledDeltaTime * 1000.0);
                bool has = FrameTimingManager.GetLatestTimings(1, timing) == 1;
                double m = main.LastValue * 1e-6, r = render.LastValue * 1e-6;
                if (has && timing[0].cpuMainThreadFrameTime > 0) m = timing[0].cpuMainThreadFrameTime;
                if (has && timing[0].cpuRenderThreadFrameTime > 0) r = timing[0].cpuRenderThreadFrameTime;
                if (m > 0) cpu.Add(m);
                if (r > 0) rt.Add(r);
                if (has && timing[0].gpuFrameTime > 0) gpu.Add(timing[0].gpuFrameTime);
                for (int p = 0; p < passes.Length; p++)
                    if (passes[p].Valid && passes[p].LastValue > 0) pass[p].Add(passes[p].LastValue * 1e-6);
                for (int c = 0; c < counters.Length; c++) count[c] += counters[c].Valid ? counters[c].LastValue : 0;
            }
            var worst = frame.OrderByDescending(f => f).Take(Math.Max(1, config.frames / 100)).Average();
            var row = new List<string> { place.name, variant, state, repeat.ToString() };
            string F(double v) => v.ToString("0.###", CultureInfo.InvariantCulture);
            row.Add(F(Median(frame))); row.Add(F(Median(cpu))); row.Add(F(Median(rt))); row.Add(F(Median(gpu)));
            row.AddRange(pass.Select(p => F(Median(p))));
            row.AddRange(count.Select((c, i) => counters[i].Valid ? F(c / config.frames) : "-1"));
            row.Add(F(worst));
            row.Add(video.Valid ? F(video.LastValue / 1048576.0) : "-1");
            File.AppendAllText(config.output, string.Join(",", row) + "\n");

            main.Dispose(); render.Dispose(); video.Dispose();
            foreach (var p in passes) p.Dispose();
            foreach (var c in counters) c.Dispose();
            // the copies of this sample are no longer current once the next one is applied
            if (copies.Count > 30) { foreach (var o in copies.Take(copies.Count - 6).ToList()) Destroy(o); copies.RemoveRange(0, copies.Count - 6); }
        }
    }
}
