using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEngine;

namespace MapTools.Editor
{
    /// <summary>Editor side of the FPS laboratory: switches, the Play mode start, the list of materials that sample the opaque
    /// texture and a Windows development build. Places: a JSON file like {"places":[{"name","eye","target","picture"}]}.</summary>
    public static class FpsLabEditor
    {
        public const string PlacesFile = "fps_places.json";
        public const string BuildDir = "Builds/FpsLab";
        public static string Raw => MapToolsConfig.Load().reportDir + "/fps-raw.csv";
        public static string PictureDir => MapToolsConfig.Load().reportDir + "/fps-shots";

        public static readonly string[] Switches =
        {
            "priming", "aoDepth", "aoDepth+aoHalf", "noOpaqueTex",
            "smallMesh=0.1", "smallMesh=0.25", "smallMesh=0.5", "shadowSmallMesh",
            "shadow=100", "shadow=75", "cascades=3", "occlusion", "occlusion+priming", "noDrawer",
            "noAnimFade",                                  // see the drawer's exclusion reasons
        };

        public static List<FpsLab.Place> Places() => JsonUtility.FromJson<FpsLab.Config>(File.ReadAllText(PlacesFile)).places;

        public static string Start(FpsLab.Config config)
        {
            if (!Application.isPlaying) return "enter Play mode first";
            Directory.CreateDirectory(Path.GetDirectoryName(config.output));
            if (!string.IsNullOrEmpty(config.pictureDir)) Directory.CreateDirectory(config.pictureDir);
            Application.runInBackground = true;               // an unfocused editor would not run the frames
            FpsLab.Begin(config);
            return "started: " + config.places.Count + " places, " + config.variants.Count + " switches";
        }

        public static string OpaqueTextureUsers(string scene)
        {
            var sample = new Regex("_CameraOpaqueTexture|SampleSceneColor|SceneColorNode|DeclareOpaqueTexture");
            var materials = AssetDatabase.GetDependencies(scene, true).Where(p => p.EndsWith(".mat") || p.EndsWith(".asset") || p.EndsWith(".prefab"))
                .SelectMany(p => AssetDatabase.LoadAllAssetsAtPath(p).OfType<Material>()).Distinct().ToList();
            var hits = new StringBuilder();
            var shaders = new HashSet<string>();
            foreach (var m in materials)
            {
                if (m.shader == null) continue;
                var path = AssetDatabase.GetAssetPath(m.shader);
                shaders.Add(m.shader.name);
                if (!File.Exists(path)) continue;                  // built-in resource
                // the shader and its own includes; URP's libraries declare the texture without sampling it
                var files = AssetDatabase.GetDependencies(path, true).Append(path).Distinct()
                    .Where(f => !f.StartsWith("Packages/com.unity.render-pipelines") && File.Exists(f) && Regex.IsMatch(f, @"\.(shader|hlsl|cginc|shadergraph|shadersubgraph)$"));
                if (files.Any(f => sample.IsMatch(File.ReadAllText(f)))) hits.AppendLine(AssetDatabase.GetAssetPath(m) + " (" + m.shader.name + ")");
            }
            return $"{materials.Count} materials, {shaders.Count} shaders; sampling the opaque texture:\n{(hits.Length == 0 ? "none\n" : hits.ToString())}"
                   + string.Join("; ", shaders.OrderBy(s => s));
        }

        public static string Build()
        {
            Directory.CreateDirectory(BuildDir);
            var config = new FpsLab.Config { places = Places(), pictures = false, walk = true, repeats = 1, warmUp = 10f, settle = 1f };
            File.WriteAllText(BuildDir + "/places.json", JsonUtility.ToJson(config, true));
            var report = BuildPipeline.BuildPlayer(new BuildPlayerOptions
            {
                scenes = new[] { MapToolsConfig.Load().scenePath != "" ? MapToolsConfig.Load().scenePath : UnityEngine.SceneManagement.SceneManager.GetActiveScene().path },
                locationPathName = BuildDir + "/FpsLab.exe",
                target = BuildTarget.StandaloneWindows64,
                options = BuildOptions.Development,
            });
            var s = report.summary;
            return $"{s.result}: {s.totalErrors} errors, {s.totalSize / 1048576} MB, {s.totalTime.TotalSeconds:F0} s\n"
                   + string.Join("\n", report.steps.SelectMany(x => x.messages).Where(m => m.type == LogType.Error).Take(8).Select(m => m.content));
        }
    }
}
