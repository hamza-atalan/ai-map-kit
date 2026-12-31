using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

// Takes the pictures listed in room_check.json. Batch: -executeMethod RoomShots.Take
public static class RoomShots
{
    [MenuItem("RoomCheck/Take pictures")]
    public static void Take()
    {
        var cfg = RoomConfig.Load();
        ShaderUtil.allowAsyncCompilation = false;
        EditorSceneManager.OpenScene(cfg.scene);
        foreach (var m in Object.FindObjectsByType<MonoBehaviour>(FindObjectsSortMode.None)) m.SendMessage("Apply", SendMessageOptions.DontRequireReceiver);
        if (Camera.main == null || Camera.main.transform.parent == null) throw new System.Exception("RoomShots: the main camera must be a child of the player object");
        var cam = Camera.main;
        var player = cam.transform.parent;
        Directory.CreateDirectory(cfg.shotFolder);
        var rt = new RenderTexture(cfg.width, cfg.imageHeight, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
        var tex = new Texture2D(rt.width, rt.height, TextureFormat.RGB24, false);
        foreach (var c in cfg.shots)
        {
            player.position = new Vector3(c.x, 0, c.z);
            player.rotation = Quaternion.identity;
            cam.transform.localPosition = new Vector3(0, cfg.eye, 0);
            cam.transform.rotation = Quaternion.LookRotation(c.look - cam.transform.position);
            cam.fieldOfView = c.fov;
            var request = new UniversalRenderPipeline.SingleCameraRequest { destination = rt };
            for (int i = 0; i < 3; i++) RenderPipeline.SubmitRenderRequest(cam, request);
            RenderTexture.active = rt;
            tex.ReadPixels(new Rect(0, 0, rt.width, rt.height), 0, 0);
            tex.Apply();
            RenderTexture.active = null;
            File.WriteAllBytes(cfg.shotFolder + "/" + c.name + ".png", tex.EncodeToPNG());
        }
        Debug.Log("ROOM pictures: " + cfg.shots.Length);
    }
}
