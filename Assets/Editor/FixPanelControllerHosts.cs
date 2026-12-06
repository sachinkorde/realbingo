using System.Linq;
using UnityEditor;
using UnityEditor.Events;
using UnityEditorInternal;
using UnityEngine;
using UnityEngine.Events;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

/// <summary>
/// Fixes My Referrals / Commission not opening.
///
/// The bug
/// -------
/// Both controllers were put ON the panel they control, and those panels
/// start inactive. A UnityEvent will not invoke a persistent call whose
/// target component sits on an inactive GameObject, so clicking the menu
/// button did nothing at all - no error, no panel.
///
/// Why Refer and Earn works
/// ------------------------
/// Its controller lives on "ReferAndEarnPanel": a bare root GameObject that
/// is always ACTIVE, holding nothing but the script, with panelParent
/// pointing at the inactive UICanvas/ReferAndEarn popup. That is the
/// convention in this scene, and it is what these two now follow.
///
/// The components are moved with ComponentUtility so every serialised
/// reference already wired (rowPrefab, contentParent, totals, close button)
/// survives the move - re-adding them by hand would drop all of it.
///
/// Run:  Tools > Real Bingo > Fix Panel Controller Hosts
/// </summary>
public static class FixPanelControllerHosts
{
    const string Canvas = "PaymentAndProfile and BankDetails-Canvas";

    [MenuItem("Tools/Real Bingo/Fix Panel Controller Hosts")]
    public static void Run()
    {
        int n = 0;
        n += Move<MyReferralsPanel>("MyReferralsPanel", "MyReferralsController",
                                    p => new UnityAction(p.OpenPanel), "My Referrals") ? 1 : 0;
        n += Move<CommissionPanel>("CommissionPanel", "CommissionController",
                                   p => new UnityAction(p.OpenPanel), "Commission") ? 1 : 0;

        UnityEditor.SceneManagement.EditorSceneManager.MarkSceneDirty(
            SceneManager.GetActiveScene());
        Debug.Log($"[RealBingo] Rehosted {n}/2 controllers. SAVE THE SCENE to keep this.");
    }

    static bool Move<T>(string panelName, string hostName,
                        System.Func<T, UnityAction> call, string buttonName)
        where T : MonoBehaviour
    {
        GameObject canvas = Root(Canvas);
        if (canvas == null) { Err($"'{Canvas}' not found."); return false; }

        Transform panel = canvas.transform.Find(panelName);
        if (panel == null) { Err($"{panelName} not found."); return false; }

        T existing = panel.GetComponent<T>();
        T host = FindHost<T>(hostName);

        if (existing == null && host != null)
        {
            // already rehosted on an earlier run - just make sure it is active
            host.gameObject.SetActive(true);
            return Repoint(buttonName, call(host));
        }

        if (existing == null) { Err($"No {typeof(T).Name} on {panelName}."); return false; }

        GameObject go = host != null ? host.gameObject : new GameObject(hostName);
        go.SetActive(true);

        if (host == null)
        {
            // copy, do not re-create: the wired references must survive
            ComponentUtility.CopyComponent(existing);
            ComponentUtility.PasteComponentAsNew(go);
            host = go.GetComponent<T>();
        }

        if (host == null) { Err($"Could not copy {typeof(T).Name} onto {hostName}."); return false; }

        Object.DestroyImmediate(existing);
        return Repoint(buttonName, call(host));
    }

    static T FindHost<T>(string name) where T : MonoBehaviour
    {
        return Object.FindObjectsByType<T>(FindObjectsInactive.Include, FindObjectsSortMode.None)
                     .FirstOrDefault(c => c.gameObject.name == name);
    }

    static bool Repoint(string buttonName, UnityAction call)
    {
        Button b = Resources.FindObjectsOfTypeAll<Button>()
                            .FirstOrDefault(x => x.name == buttonName && x.gameObject.scene.IsValid());
        if (b == null) { Err($"Menu button '{buttonName}' not found."); return false; }

        for (int i = b.onClick.GetPersistentEventCount() - 1; i >= 0; i--)
            UnityEventTools.RemovePersistentListener(b.onClick, i);

        UnityEventTools.AddVoidPersistentListener(b.onClick, call);
        return true;
    }

    static GameObject Root(string name)
    {
        foreach (GameObject go in SceneManager.GetActiveScene().GetRootGameObjects())
            if (go.name == name) return go;
        return null;
    }

    static void Err(string m) => Debug.LogError("[RealBingo] " + m);
}
