using UnityEditor;

namespace MapTools.Editor
{
    /// <summary>Checkmark toggle for the Play-mode preview player. Stored per machine in EditorPrefs (not in the project).</summary>
    public static class PreviewPlayerMenu
    {
        const string Path = "MapTools/Preview Player";

        [MenuItem(Path, false, 200)]
        static void Toggle()
        {
            bool on = !EditorPrefs.GetBool(PreviewPlayer.PrefKey, false);
            EditorPrefs.SetBool(PreviewPlayer.PrefKey, on);
            UnityEngine.Debug.Log("[PreviewPlayer] " + (on ? "ON: the player spawns when you press Play." : "OFF: Play mode starts normally."));
        }

        [MenuItem(Path, true)]
        static bool ToggleValidate()
        {
            Menu.SetChecked(Path, EditorPrefs.GetBool(PreviewPlayer.PrefKey, false));
            return true;
        }
    }
}
