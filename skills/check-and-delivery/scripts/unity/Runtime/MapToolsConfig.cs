using System;
using System.IO;
using UnityEngine;

namespace MapTools
{
    /// <summary>Settings of the map tools: map_tools.json in the project folder (or the file in the MAP_TOOLS environment
    /// variable). Every field is optional; example: map_tools.example.json.</summary>
    [Serializable]
    public class MapToolsConfig
    {
        // names
        public string rootName = "";                     // walk check: root of the generated map; empty = every active root
        public string groupPrefix = "";                  // walk check: a parent with this prefix and 2+ children is a folder, not a piece
        public string playerStartName = "PlayerStart";
        public string walkPathName = "WalkPath";         // its children, in order, are the waypoints
        public string[] skipNames = { "Ivy", "Grass", "Tree", "Bush", "Fern", "Flower", "Terrain", "Sun", "Volume", "Camera" };
        public string[] skipRootSuffixes = { "_OLD" };
        // folders, relative to the project folder; keep them outside Assets
        public string reportDir = "MapReports";
        public string exportDir = "SceneExport";
        public string scenePath = "";                    // export and FPS build; empty = the open scene
        // player
        public float height = 1.8f, radius = 0.35f, stepOffset = 0.4f, slopeLimit = 45f;
        public float walkSpeed = 5f, runSpeed = 8f, jumpHeight = 0.9f, gravity = -20f;
        // top-down overlay: frame = anchor object + local offset; u to the right, s away from the anchor
        public string anchorName = "";                   // empty = world origin, s = +z
        public Vector3 anchorOffset = Vector3.zero;
        public Vector3 anchorForward = Vector3.forward;  // local direction of +s
        public float overlayU = 0f, overlayS = 0f, overlayHalf = 30f, overlayCameraHeight = 300f;
        public int overlayPixels = 1000;

        public static string File_ => Environment.GetEnvironmentVariable("MAP_TOOLS") ?? "map_tools.json";

        public static MapToolsConfig Load()
        {
            var c = new MapToolsConfig();
            if (File.Exists(File_)) JsonUtility.FromJsonOverwrite(File.ReadAllText(File_), c);
            return c;
        }
    }
}
