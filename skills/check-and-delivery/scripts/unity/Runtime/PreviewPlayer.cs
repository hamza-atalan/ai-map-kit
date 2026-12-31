using UnityEngine;
#if ENABLE_INPUT_SYSTEM
using UnityEngine.InputSystem;
#endif
#if UNITY_EDITOR
using UnityEditor;
#endif
using UnityEngine.Rendering.Universal;

namespace MapTools
{
    /// <summary>
    /// Third-person walker for judging scale and walkability. Not part of any delivery. Spawned from code on Play (nothing is
    /// saved into the scene), only when the menu toggle "MapTools/Preview Player" is on. Sizes: map_tools.json (MapToolsConfig).
    /// Controls: WASD / arrows move, Shift run, Space jump, right mouse orbit, wheel zoom, Esc frees the cursor, F1 HUD.
    /// </summary>
    public class PreviewPlayer : MonoBehaviour
    {
        public const string PrefKey = "MapTools_PreviewPlayer";
        public const float ZoomMin = 1.5f, ZoomMax = 30f, ZoomDefault = 9f, PitchDefault = 18f;

        MapToolsConfig cfg;
        CharacterController cc;
        Camera cam;
        Transform body;
        float yaw, pitch = PitchDefault, dist = ZoomDefault;
        float vy;
        Vector3 lastPos;
        float speedShown;
        bool hud = true, orbiting, cursorFreed;
        bool grounded;

        // ---------------------------------------------------------------- boot
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Boot()
        {
#if UNITY_EDITOR
            if (!EditorPrefs.GetBool(PrefKey, false)) return;
            if (FindFirstObjectByType<PreviewPlayer>() != null) return;

            Vector3 pos; float yawStart = 0f;
            var start = GameObject.Find(MapToolsConfig.Load().playerStartName);
            if (start != null) { pos = start.transform.position + Vector3.up * 0.05f; yawStart = start.transform.eulerAngles.y; }
            else
            {
                Vector3 pivot = Vector3.zero;
                var sv = SceneView.lastActiveSceneView;
                if (sv != null) pivot = sv.pivot;
                else if (Terrain.activeTerrain != null) { var t = Terrain.activeTerrain.terrainData.size; pivot = new Vector3(t.x * 0.5f, 0f, t.z * 0.5f); }
                pos = SnapToGround(pivot);
            }

            var go = new GameObject("PreviewPlayer");
            go.transform.position = pos;
            go.transform.rotation = Quaternion.Euler(0f, yawStart, 0f);
            go.AddComponent<PreviewPlayer>();
#endif
        }

        static Vector3 SnapToGround(Vector3 p)
        {
            // ray from far above, so that a pivot in the sky still finds the ground
            var from = new Vector3(p.x, Mathf.Max(p.y, 0f) + 1000f, p.z);
            if (Physics.Raycast(from, Vector3.down, out var hit, 3000f, ~0, QueryTriggerInteraction.Ignore)) return hit.point + Vector3.up * 0.05f;
            return p + Vector3.up * 0.05f;
        }

        void Awake()
        {
            yaw = transform.eulerAngles.y;
            cfg = MapToolsConfig.Load();

            cc = gameObject.AddComponent<CharacterController>();
            cc.height = cfg.height; cc.radius = cfg.radius; cc.center = new Vector3(0f, cfg.height * 0.5f, 0f);
            cc.stepOffset = cfg.stepOffset; cc.slopeLimit = cfg.slopeLimit; cc.skinWidth = 0.03f;

            // visible capsule of the player's size (Unity's primitive is 2 m tall, 1 m wide) + a small nose so the facing is readable
            var cap = GameObject.CreatePrimitive(PrimitiveType.Capsule);
            cap.name = "Body";
            Destroy(cap.GetComponent<Collider>());
            body = cap.transform; body.SetParent(transform, false);
            body.localScale = new Vector3(cfg.radius * 2f, cfg.height * 0.5f, cfg.radius * 2f);
            body.localPosition = new Vector3(0f, cfg.height * 0.5f, 0f);
            Tint(cap, new Color(0.95f, 0.55f, 0.15f));
            var nose = GameObject.CreatePrimitive(PrimitiveType.Cube);
            nose.name = "Nose"; Destroy(nose.GetComponent<Collider>());
            nose.transform.SetParent(transform, false);
            nose.transform.localScale = new Vector3(0.18f, 0.12f, 0.3f);
            nose.transform.localPosition = new Vector3(0f, cfg.height * 0.83f, cfg.radius);
            Tint(nose, new Color(0.15f, 0.15f, 0.15f));

            SetupCamera();
            lastPos = transform.position;
        }

        static void Tint(GameObject g, Color c)
        {
            var r = g.GetComponent<Renderer>(); if (r == null) return;
            r.renderingLayerMask = uint.MaxValue;                              // lit by lamps of every rendering layer
            r.material.color = c;
            if (r.material.HasProperty("_BaseColor")) r.material.SetColor("_BaseColor", c);
        }

        void SetupCamera()
        {
            // reuse the scene's camera so URP data and Volumes keep working; other cameras and listeners are muted for this Play session
            cam = Camera.main;
            if (cam == null) foreach (var c in FindObjectsByType<Camera>(FindObjectsSortMode.None)) { if (c.enabled && c.targetTexture == null) { cam = c; break; } }
            if (cam == null)
            {
                var go = new GameObject("PreviewCamera"); go.tag = "MainCamera";
                cam = go.AddComponent<Camera>(); cam.nearClipPlane = 0.2f; cam.farClipPlane = 3000f; cam.fieldOfView = 60f;
                go.AddComponent<AudioListener>();
                cam.GetUniversalAdditionalCameraData().renderPostProcessing = true;
            }
            foreach (var c in FindObjectsByType<Camera>(FindObjectsSortMode.None)) if (c != cam && c.targetTexture == null) c.enabled = false;
            foreach (var l in FindObjectsByType<AudioListener>(FindObjectsSortMode.None)) if (l.gameObject != cam.gameObject) l.enabled = false;
            if (cam.nearClipPlane > 0.3f) cam.nearClipPlane = 0.3f;
        }

        // ---------------------------------------------------------------- input (new Input System first, legacy fallback)
        static Vector2 MoveInput()
        {
#if ENABLE_INPUT_SYSTEM
            var k = Keyboard.current; if (k == null) return Vector2.zero;
            float x = (k.dKey.isPressed || k.rightArrowKey.isPressed ? 1f : 0f) - (k.aKey.isPressed || k.leftArrowKey.isPressed ? 1f : 0f);
            float y = (k.wKey.isPressed || k.upArrowKey.isPressed ? 1f : 0f) - (k.sKey.isPressed || k.downArrowKey.isPressed ? 1f : 0f);
            return new Vector2(x, y);
#elif ENABLE_LEGACY_INPUT_MANAGER
            return new Vector2(Input.GetAxisRaw("Horizontal"), Input.GetAxisRaw("Vertical"));
#else
            return Vector2.zero;
#endif
        }

        static bool RunHeld()
        {
#if ENABLE_INPUT_SYSTEM
            var k = Keyboard.current; return k != null && (k.leftShiftKey.isPressed || k.rightShiftKey.isPressed);
#elif ENABLE_LEGACY_INPUT_MANAGER
            return Input.GetKey(KeyCode.LeftShift) || Input.GetKey(KeyCode.RightShift);
#else
            return false;
#endif
        }

        static bool JumpPressed()
        {
#if ENABLE_INPUT_SYSTEM
            var k = Keyboard.current; return k != null && k.spaceKey.wasPressedThisFrame;
#elif ENABLE_LEGACY_INPUT_MANAGER
            return Input.GetKeyDown(KeyCode.Space);
#else
            return false;
#endif
        }

        static bool KeyDown(bool esc)
        {
#if ENABLE_INPUT_SYSTEM
            var k = Keyboard.current; if (k == null) return false;
            return esc ? k.escapeKey.wasPressedThisFrame : k.f1Key.wasPressedThisFrame;
#elif ENABLE_LEGACY_INPUT_MANAGER
            return Input.GetKeyDown(esc ? KeyCode.Escape : KeyCode.F1);
#else
            return false;
#endif
        }

        static bool RightMouseHeld()
        {
#if ENABLE_INPUT_SYSTEM
            var m = Mouse.current; return m != null && m.rightButton.isPressed;
#elif ENABLE_LEGACY_INPUT_MANAGER
            return Input.GetMouseButton(1);
#else
            return false;
#endif
        }

        static Vector2 MouseDelta()
        {
#if ENABLE_INPUT_SYSTEM
            var m = Mouse.current; return m == null ? Vector2.zero : m.delta.ReadValue() * 0.12f;
#elif ENABLE_LEGACY_INPUT_MANAGER
            return new Vector2(Input.GetAxis("Mouse X"), Input.GetAxis("Mouse Y")) * 3f;
#else
            return Vector2.zero;
#endif
        }

        static float ScrollNotches()
        {
#if ENABLE_INPUT_SYSTEM
            var m = Mouse.current; if (m == null) return 0f;
            float s = m.scroll.ReadValue().y; return Mathf.Abs(s) > 10f ? s / 120f : s;   // Windows reports 120 per notch
#elif ENABLE_LEGACY_INPUT_MANAGER
            return Input.mouseScrollDelta.y;
#else
            return 0f;
#endif
        }

        // ---------------------------------------------------------------- update
        void Update()
        {
            if (KeyDown(false)) hud = !hud;
            if (KeyDown(true)) { cursorFreed = true; ReleaseCursor(); }

            bool rmb = RightMouseHeld();
            if (!rmb) cursorFreed = false;                 // Esc only suppresses the orbit until the button is pressed again
            orbiting = rmb && !cursorFreed;
            if (orbiting)
            {
                if (Cursor.lockState != CursorLockMode.Locked) { Cursor.lockState = CursorLockMode.Locked; Cursor.visible = false; }
                var d = MouseDelta();
                yaw += d.x; pitch = Mathf.Clamp(pitch - d.y, -10f, 88f);
            }
            else if (Cursor.lockState != CursorLockMode.None) ReleaseCursor();

            float sc = ScrollNotches();
            if (Mathf.Abs(sc) > 0.001f) dist = Mathf.Clamp(dist * Mathf.Pow(0.85f, sc), ZoomMin, ZoomMax);   // multiplicative: fine control close, fast far

            // movement relative to the camera yaw
            var mv = MoveInput();
            var fwd = Quaternion.Euler(0f, yaw, 0f) * Vector3.forward; var right = Quaternion.Euler(0f, yaw, 0f) * Vector3.right;
            var dir = (fwd * mv.y + right * mv.x); if (dir.sqrMagnitude > 1f) dir.Normalize();
            float speed = RunHeld() ? cfg.runSpeed : cfg.walkSpeed;

            grounded = cc.isGrounded;
            if (grounded && vy < 0f) vy = -2f;
            if (grounded && JumpPressed()) vy = Mathf.Sqrt(2f * -cfg.gravity * cfg.jumpHeight);
            float vyOld = vy;
            vy += cfg.gravity * Time.deltaTime;

            // average of old and new vertical speed (Verlet): the jump peak is exactly jumpHeight at any frame rate
            var vel = dir * speed; vel.y = (vyOld + vy) * 0.5f;
            cc.Move(vel * Time.deltaTime);
            if (dir.sqrMagnitude > 0.01f) transform.rotation = Quaternion.Slerp(transform.rotation, Quaternion.LookRotation(dir), 14f * Time.deltaTime);

            var flat = transform.position - lastPos; flat.y = 0f;
            speedShown = Mathf.Lerp(speedShown, flat.magnitude / Mathf.Max(Time.deltaTime, 1e-4f), 0.25f);
            lastPos = transform.position;
        }

        static void ReleaseCursor() { Cursor.lockState = CursorLockMode.None; Cursor.visible = true; }

        void LateUpdate()
        {
            if (cam == null) return;
            var pivot = transform.position + Vector3.up * (cfg.height * 0.9f);
            var rot = Quaternion.Euler(pitch, yaw, 0f);
            var back = rot * Vector3.back;
            float want = dist, use = want;
            // camera collision: sphere cast from the head toward the wanted position, ignoring the player itself
            var hits = Physics.SphereCastAll(pivot, 0.25f, back, want, ~0, QueryTriggerInteraction.Ignore);
            foreach (var h in hits)
            {
                if (h.collider.transform.IsChildOf(transform) || h.distance <= 0f) continue;
                use = Mathf.Min(use, h.distance);
            }
            use = Mathf.Max(use, 0.4f);
            cam.transform.SetPositionAndRotation(pivot + back * use, rot);
        }

        void OnGUI()
        {
            if (!hud) return;
            var p = transform.position;
            float ground = float.NaN;
            if (Physics.Raycast(p + Vector3.up * 0.1f, Vector3.down, out var hit, 500f, ~0, QueryTriggerInteraction.Ignore)) ground = hit.point.y;
            string txt = "Preview Player  (F1 hide)\n" +
                         "pos     " + p.x.ToString("F1") + ", " + p.y.ToString("F1") + ", " + p.z.ToString("F1") + "\n" +
                         "ground  " + (float.IsNaN(ground) ? "none" : ground.ToString("F2") + " m") + "\n" +
                         "grounded " + grounded + "    speed " + speedShown.ToString("F1") + " m/s\n" +
                         "WASD move  Shift run  Space jump  RMB orbit  wheel zoom (" + dist.ToString("F1") + " m)  Esc cursor";
            var style = new GUIStyle(GUI.skin.box) { alignment = TextAnchor.UpperLeft, fontSize = 12 };
            GUI.Box(new Rect(8, 8, 430, 96), txt, style);
        }

        void OnDestroy() { if (Cursor.lockState != CursorLockMode.None) ReleaseCursor(); }
    }
}
