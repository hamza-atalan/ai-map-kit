using System;
using System.IO;
using UnityEngine;

// Settings of RoomShots and RoomCheck: room_check.json in the project folder (example: room_check.example.json).
// Batch mode can point to another file with the environment variable ROOM_CHECK.
[Serializable]
public class RoomConfig
{
    [Serializable] public class Spot { public string name; public float x, z; }
    [Serializable] public class Rect2 { public float x0, z0, x1, z1; public bool Has(float x, float z) => x > x0 && x < x1 && z > z0 && z < z1; }
    [Serializable] public class Shot { public string name; public float x, z, fov = 62; public Vector3 look; }

    public string scene, ceiling, colliderSuffix = "_collider", report = "room_check.txt", shotFolder = "Shots";
    public string[] skipShaders = new string[0];
    public float eye = 1.7f, cell = 0.2f, radius = 0.35f, height = 1.8f, stepOffset = 0.3f, minY = -0.5f, maxY = 2.5f, startY = 0.03f;
    public int width = 1600, imageHeight = 900;
    public Vector2 start;                 // walking starts here (x, z)
    public Rect2 limit;                   // the walk search does not leave this
    public Rect2[] inside;                // standing outside all of these = the player got out
    public Spot[] targets;                // places that must be reachable
    public Vector3 plug, plugSize;        // planted obstacle: must cut off plugTarget
    public string plugTarget;
    public Shot[] shots;

    public static RoomConfig Load()
    {
        var path = Environment.GetEnvironmentVariable("ROOM_CHECK");
        return JsonUtility.FromJson<RoomConfig>(File.ReadAllText(string.IsNullOrEmpty(path) ? "room_check.json" : path));
    }
}
