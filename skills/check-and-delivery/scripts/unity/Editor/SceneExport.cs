using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using Object = UnityEngine.Object;

namespace MapTools.Editor
{
    /// <summary>
    /// Turns the open scene into plain files (format "map-scene-export" 1) that scripts/scene_io.py reads, so that the fault
    /// search can run outside Unity. It only reads the scene. One unit of work is one object, mesh, texture or file block,
    /// so no step blocks the editor. Nothing starts by itself. Folders and scene: map_tools.json.
    /// </summary>
    public static partial class SceneExport
    {
        static MapToolsConfig cfg = MapToolsConfig.Load();
        public static string Root => Path.GetFullPath(cfg.exportDir).Replace('\\', '/');
        static string ScenePath => cfg.scenePath != "" ? cfg.scenePath : SceneManager.GetActiveScene().path;
        const long ChunkLimit = 128L << 20;

        enum Phase { Objects, Lods, Meshes, Materials, Textures, Lights, Markers, Terrain, Trees, Hash, Manifest, Done }

        [Serializable]
        class State
        {
            public string section, folder, sceneSha, started, finished;
            public int phase, index, resumes, chunk;
            public double longestStep;
            public List<string> files = new List<string>();
            public List<long> lengths = new List<long>();
            public List<string> hashes = new List<string>();
            public List<string> notes = new List<string>();
        }

        static State st;
        static Plan plan;
        static bool menuDriver;
        static int progressId = -1;
        static double lastSave;
        static double longestTick;

        // ---------------------------------------------------------------- menu and public calls

        [MenuItem("MapTools/Scene Export/Start")] static void MenuAll() => MenuStart("all");
        [MenuItem("MapTools/Scene Export/Stop")] static void MenuStop() => UnityEngine.Debug.Log(Stop());
        [MenuItem("MapTools/Scene Export/Resume")] static void MenuResume() { UnityEngine.Debug.Log(Resume()); Drive(); }
        [MenuItem("MapTools/Scene Export/Status")] static void MenuStatus() => UnityEngine.Debug.Log(Status());

        /// <summary>Batch mode: -executeMethod MapTools.Editor.SceneExport.Batch</summary>
        public static void Batch()
        {
            cfg = MapToolsConfig.Load();
            if (cfg.scenePath != "") EditorSceneManager.OpenScene(cfg.scenePath);
            UnityEngine.Debug.Log("[SceneExport] " + Start("all"));
            var last = "";
            while (st != null) last = Step(45);
            UnityEngine.Debug.Log("[SceneExport] " + last);
            if (!last.StartsWith("DONE")) EditorApplication.Exit(1);
        }

        static void MenuStart(string section) { UnityEngine.Debug.Log(Start(section)); Drive(); }

        /// <summary>Lets EditorApplication.update do the work, at most 0.3 s per tick (the menu way).</summary>
        public static void Drive()
        {
            if (st == null || menuDriver) return;
            menuDriver = true;
            longestTick = 0;
            EditorApplication.update += Tick;
        }

        static void Undrive()
        {
            if (!menuDriver) return;
            menuDriver = false;
            EditorApplication.update -= Tick;
        }

        static void Tick()
        {
            try { Run(0.3); }
            catch (Exception e) { UnityEngine.Debug.LogException(e); Stop(); }
        }

        static string Refusal()
        {
            if (Application.isPlaying) return "REFUSED: Play mode";
            if (EditorApplication.isCompiling) return "REFUSED: compiling";
            var s = SceneManager.GetActiveScene();
            if (SceneManager.sceneCount != 1 || s.path == "" || s.path != ScenePath) return "REFUSED: open one saved scene (scenePath) alone";
            if (s.isDirty) return "REFUSED: the scene has unsaved changes (not saved by this tool)";
            return null;
        }

        public static string Start(string section, string sub = null)
        {
            cfg = MapToolsConfig.Load();
            var no = Refusal();
            if (no != null) return no;
            if (st != null) return "REFUSED: an export is running, Stop it first";
            if (string.IsNullOrEmpty(section) || section.IndexOfAny(Path.GetInvalidFileNameChars()) >= 0) return "REFUSED: section " + section;
            var parent = (sub == null ? Root : Root + "/" + sub) + "/" + section;
            var stamp = DateTime.Now.ToString("yyyyMMdd-HHmm", CultureInfo.InvariantCulture);
            var folder = parent + "/" + stamp;
            for (var i = 2; Directory.Exists(folder); i++) folder = parent + "/" + stamp + "-" + i;
            Directory.CreateDirectory(folder);
            st = new State { section = section, folder = folder, sceneSha = Sha(ScenePath), started = Now() };
            plan = null;
            Save();
            Begin();
            return "started " + folder;
        }

        static void Begin()
        {
            AssemblyReloadEvents.beforeAssemblyReload += OnReload;
            progressId = UnityEditor.Progress.Start("Scene export " + st.section);
            UnityEditor.Progress.RegisterCancelCallback(progressId, () => { Stop(); return true; });
        }

        static void End()
        {
            Undrive();
            AssemblyReloadEvents.beforeAssemblyReload -= OnReload;
            if (progressId >= 0 && UnityEditor.Progress.Exists(progressId))
            {
                UnityEditor.Progress.UnregisterCancelCallback(progressId);
                UnityEditor.Progress.Remove(progressId);
            }
            progressId = -1;
            st = null;
            plan = null;
        }

        static void OnReload()
        {
            if (st != null) Save();
        }

        public static string Stop()
        {
            if (st == null) return "nothing is running";
            Save();
            var text = "stopped: " + Where();
            End();
            return text;
        }

        public static string Status() => st == null ? "nothing is running" : Where();

        static string Where()
        {
            var phase = (Phase)st.phase;
            var total = plan == null ? 0 : Count(phase);
            return $"{st.section} {phase} {st.index} of {total}, {st.lengths.Sum() / 1048576.0:F1} MB, longest step {st.longestStep:F2} s, menu tick {longestTick:F2} s, {st.folder}";
        }

        public static string Resume()
        {
            var no = Refusal();
            if (no != null) return no;
            if (st != null) return "REFUSED: an export is running";
            if (!Directory.Exists(Root)) return "nothing to resume";
            var found = Directory.GetFiles(Root, "state.json", SearchOption.AllDirectories)
                .OrderByDescending(File.GetLastWriteTimeUtc)
                .Select(p => JsonUtility.FromJson<State>(File.ReadAllText(p)))
                .FirstOrDefault(s => s.phase != (int)Phase.Done);
            if (found == null) return "nothing to resume";
            if (Sha(ScenePath) != found.sceneSha) return "REFUSED: the scene file changed, a new export is needed";
            for (var i = 0; i < found.files.Count; i++)
                using (var f = new FileStream(found.folder + "/" + found.files[i], FileMode.OpenOrCreate, FileAccess.Write))
                    f.SetLength(found.lengths[i]);
            st = found;
            st.resumes++;
            plan = null;
            hash = null;
            Save();
            Begin();
            return $"resumed {st.folder} at {(Phase)st.phase} {st.index}";
        }

        /// <summary>One slice of work for MCP, at most 45 s. Turns the menu driver off.</summary>
        public static string Step(double seconds) => StepTo(seconds, -1);

        /// <summary>As Step, but also returns once this share (0..1) of all units is done (for the stop/resume proof).</summary>
        public static string StepTo(double seconds, double share)
        {
            if (st == null) return "nothing is running";
            var no = Refusal();
            if (no != null) { Stop(); return no; }
            Undrive();
            return Run(Math.Min(seconds, 45), share);
        }

        static string Run(double budget, double share = -1)
        {
            if (st == null) return "nothing is running";
            var clock = Stopwatch.StartNew();
            if (plan == null) plan = Plan.Build(st.section);
            var total = Enumerable.Range(0, (int)Phase.Done).Sum(i => Count((Phase)i));
            while ((Phase)st.phase != Phase.Done)
            {
                var count = Count((Phase)st.phase);
                if (st.index < count)
                {
                    Unit((Phase)st.phase, st.index);
                    st.index++;
                }
                if (st.index >= count && (Phase)st.phase != Phase.Done)
                {
                    st.phase++;
                    st.index = 0;
                }
                st.longestStep = Math.Max(st.longestStep, clock.Elapsed.TotalSeconds);
                if (EditorApplication.timeSinceStartup - lastSave > 2) Save();
                if (clock.Elapsed.TotalSeconds >= budget) break;
                if (share >= 0 && Done() >= share * total) break;
            }
            st.longestStep = Math.Max(st.longestStep, clock.Elapsed.TotalSeconds);
            longestTick = Math.Max(longestTick, menuDriver ? clock.Elapsed.TotalSeconds : 0);
            if ((Phase)st.phase == Phase.Done)
            {
                Save();
                var text = $"DONE {st.folder}, longest step {st.longestStep:F2} s, menu tick {longestTick:F2} s";
                End();
                return text;
            }
            Save();
            if (progressId >= 0) UnityEditor.Progress.Report(progressId, total == 0 ? 0f : (float)Done() / total, ((Phase)st.phase).ToString());
            return $"{Where()}, {100.0 * Done() / total:F0} %";
        }

        static int Done() => Enumerable.Range(0, st.phase).Sum(i => Count((Phase)i)) + st.index;

        static void Save()
        {
            lastSave = EditorApplication.timeSinceStartup;
            var path = st.folder + "/state.json";
            File.WriteAllText(path + ".tmp", JsonUtility.ToJson(st));
            if (File.Exists(path)) File.Replace(path + ".tmp", path, null);
            else File.Move(path + ".tmp", path);
        }

        // ---------------------------------------------------------------- files

        static readonly UTF8Encoding Utf8 = new UTF8Encoding(false);

        static long Length(string name)
        {
            var i = st.files.IndexOf(name);
            return i < 0 ? 0 : st.lengths[i];
        }

        static void Append(string name, byte[] bytes)
        {
            var i = st.files.IndexOf(name);
            if (i < 0)
            {
                i = st.files.Count;
                st.files.Add(name);
                st.lengths.Add(0);
            }
            var path = st.folder + "/" + name;
            Directory.CreateDirectory(Path.GetDirectoryName(path));
            using (var f = new FileStream(path, FileMode.OpenOrCreate, FileAccess.Write))
            {
                f.SetLength(st.lengths[i]);
                f.Position = st.lengths[i];
                f.Write(bytes, 0, bytes.Length);
                st.lengths[i] = f.Length;
            }
        }

        static void Line(string name, string json) => Append(name, Utf8.GetBytes(json + "\n"));

        static string Sha(string path)
        {
            using (var sha = SHA256.Create())
            using (var f = File.OpenRead(path))
                return Hex(sha.ComputeHash(f));
        }

        static string Hex(byte[] b) => BitConverter.ToString(b).Replace("-", "").ToLowerInvariant();
        static string Now() => DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss", CultureInfo.InvariantCulture);

        // ---------------------------------------------------------------- JSON writing

        static string Str(string s)
        {
            if (s == null) return "null";
            var b = new StringBuilder("\"");
            foreach (var c in s)
                if (c == '"' || c == '\\') b.Append('\\').Append(c);
                else if (c < ' ') b.Append("\\u").Append(((int)c).ToString("x4"));
                else b.Append(c);
            return b.Append('"').ToString();
        }

        static string Num(float f) => float.IsNaN(f) || float.IsInfinity(f) ? "0" : f.ToString("G9", CultureInfo.InvariantCulture);
        static string Arr(params float[] f) => "[" + string.Join(",", f.Select(Num)) + "]";
        static string Vec(Vector3 v) => Arr(v.x, v.y, v.z);
        static string Vec(Vector2 v) => Arr(v.x, v.y);
        static string List(IEnumerable<string> items) => "[" + string.Join(",", items) + "]";
        static string Flag(bool b) => b ? "true" : "false";
        static string Box(Bounds b) => "{\"min\":" + Vec(b.min) + ",\"max\":" + Vec(b.max) + "}";

        static string Matrix(Matrix4x4 m) => Arr(m.m00, m.m01, m.m02, m.m03, m.m10, m.m11, m.m12, m.m13, m.m20, m.m21, m.m22, m.m23);
    }
}
