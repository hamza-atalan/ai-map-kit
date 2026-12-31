using UnityEngine;

// Gives StoneRoom.shader its shared pictures and the room sizes (also in edit mode). Put one in the scene.
// Which script makes which picture: references/stone-room.md
[ExecuteAlways]
public class JoinMaps : MonoBehaviour
{
    public Texture2D joinNoise, contactWall, contactCorner, stainWall, stainFloor, mossWall, mossFloor;
    public Texture2D grit, gritNormal, worn, wornNormal, rock, rust;
    public Color ambient = new Color(0.15f, 0.155f, 0.19f);
    [Tooltip("x, y = xMin, zMin of the square the contact maps cover; z = its side (m)")] public Vector3 area;
    [Tooltip("xMin, zMin, xMax, zMax of the walkable floor")] public Vector4 room;
    [Tooltip("x = metres of all walls unrolled, y = wall height covered")] public Vector2 wallSpan;
    public float floorY;
    public Vector2 wornSize = new Vector2(8, 4);

    void OnEnable() { Apply(); }
    void OnValidate() { Apply(); }

    public void Apply()
    {
        Set("_JoinNoise", joinNoise); Set("_ContactWall", contactWall); Set("_ContactCorner", contactCorner);
        Set("_StainWall", stainWall); Set("_StainFloor", stainFloor); Set("_MossWallMap", mossWall); Set("_MossFloorMap", mossFloor);
        Set("_Grit", grit); Set("_GritN", gritNormal); Set("_Worn", worn); Set("_WornN", wornNormal); Set("_Rock", rock); Set("_RustTex", rust);
        Shader.SetGlobalVector("_RoomAmbient", ambient.linear);
        Shader.SetGlobalVector("_AreaRect", area);
        Shader.SetGlobalVector("_RoomRect", room);
        Shader.SetGlobalVector("_WallSpan", new Vector4(wallSpan.x, wallSpan.y, floorY, 0));
        Shader.SetGlobalVector("_WornSize", wornSize);
    }

    static void Set(string name, Texture t) { if (t != null) Shader.SetGlobalTexture(name, t); }
}
