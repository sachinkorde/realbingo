using System.Collections.Generic;
using System.Linq;
using TMPro;
using UnityEditor;
using UnityEditor.Events;
using UnityEngine;
using UnityEngine.Events;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

/// <summary>
/// Makes the My Referrals and Commission panels actually work.
///
/// What was wrong
/// --------------
/// Both menu buttons were wired to GameObject.SetActive(true) - the panel
/// appeared, but no controller method ever ran, so nothing loaded and the
/// other open panels were never closed. My Referrals had its controller
/// attached and fully wired but nothing called OpenPanel(); Commission had
/// no controller at all.
///
/// What this does
/// --------------
///   * repoints both menu buttons at OpenPanel() instead of SetActive
///   * adds CommissionPanel and wires every serialised field
///   * builds Assets/Prefabs/CommissionRow.prefab from the existing row so
///     the live rows look identical to the mock-up ones
///   * adds the Empty / Loading objects Commission was missing
///   * renames the PERIOD / VOLUME headers to PLAYER / BET, because the
///     server returns one entry per commission event, not weekly totals
///
/// Run:  Tools > Real Bingo > Wire Referrals + Commission
/// </summary>
public static class WireReferralAndCommission
{
    const string CanvasName = "PaymentAndProfile and BankDetails-Canvas";
    const string RowPrefabPath = "Assets/Prefabs/CommissionRow.prefab";

    static readonly Color Gold = new(0.941f, 0.808f, 0.525f);
    static readonly Color Ivory = new(0.949f, 0.922f, 0.863f);

    [MenuItem("Tools/Real Bingo/Wire Referrals + Commission")]
    public static void Run()
    {
        // One-shot. This has already run, and FixPanelControllerHosts has since moved
        // the two controllers onto their own always-active host objects. Re-running
        // this repoints the menu buttons at components that are no longer where it
        // expects them, which leaves a button with a null target and the panel dead.
        // That has happened twice, so it is a guard rather than a comment.
        if (GameObject.Find("MyReferralsController") != null ||
            GameObject.Find("CommissionController") != null)
        {
            EditorUtility.DisplayDialog("Wire Referrals + Commission",
            "This one-shot builder has already run, and the panel controllers "
            + "have since been moved onto their own always-active hosts. "
            + "Re-running it would break My Referrals and Commission again. "
            + "Use  Tools > Real Bingo > Fix Panel Controller Hosts  instead.",
            "OK");
            return;
        }

        GameObject canvas = FindRoot(CanvasName);
        if (canvas == null) { Fail($"'{CanvasName}' not found in the open scene."); return; }

        Transform referrals = canvas.transform.Find("MyReferralsPanel");
        Transform commission = canvas.transform.Find("CommissionPanel");
        if (referrals == null || commission == null)
        {
            Fail("MyReferralsPanel / CommissionPanel not found - run the build step first.");
            return;
        }

        UIManager ui = Object.FindFirstObjectByType<UIManager>(FindObjectsInactive.Include);

        int done = 0;
        done += WireReferrals(referrals, ui) ? 1 : 0;
        done += WireCommission(commission, ui) ? 1 : 0;

        EditorSceneManagerMarkDirty();
        Debug.Log($"[RealBingo] Wired {done}/2 panels. SAVE THE SCENE to keep this.");
    }

    // ------------------------------------------------------------ referrals
    static bool WireReferrals(Transform root, UIManager ui)
    {
        var panel = root.GetComponent<MyReferralsPanel>();
        if (panel == null)
        {
            Fail("MyReferralsPanel component missing on MyReferralsPanel.");
            return false;
        }

        // the controller was wired already; just make sure the optional
        // UIManager link is there so opening closes the drawer behind it
        var so = new SerializedObject(panel);
        if (so.FindProperty("uiManager").objectReferenceValue == null && ui != null)
            so.FindProperty("uiManager").objectReferenceValue = ui;
        so.ApplyModifiedPropertiesWithoutUndo();

        Button menu = FindMenuButton("My Referrals");
        if (menu == null) { Fail("Menu button 'My Referrals' not found."); return false; }

        Repoint(menu, new UnityAction(panel.OpenPanel));
        return true;
    }

    // ----------------------------------------------------------- commission
    static bool WireCommission(Transform root, UIManager ui)
    {
        Transform popup = root.Find("PopUp");
        if (popup == null) { Fail("CommissionPanel/PopUp not found."); return false; }

        Transform content = popup.Find("Scroll View/Viewport/Content");
        if (content == null) { Fail("Commission Content not found."); return false; }

        // headers: the server has no weekly buckets, so PERIOD/VOLUME are wrong
        Rename(popup, "PERIOD", "PLAYER");
        Rename(popup, "VOLUME", "BET");

        CommissionRow rowPrefab = BuildRowPrefab(content);
        if (rowPrefab == null) { Fail("Could not build CommissionRow.prefab."); return false; }

        GameObject empty = EnsureLabel(popup, "EmptyState",
            "No commission yet.", new Vector2(0, -40), 900, 60, Ivory);
        GameObject loading = EnsureLabel(popup, "Loading",
            "Loading...", new Vector2(0, -40), 500, 60, Gold);
        empty.SetActive(false);
        loading.SetActive(false);

        var panel = root.GetComponent<CommissionPanel>() ?? root.gameObject.AddComponent<CommissionPanel>();

        Button close = popup.Find("CloseBtn")?.GetComponent<Button>();
        TMP_Text total = FindTotalValue(popup);

        // Its own label, NOT the panel Title: pointing levelText at the title
        // would replace "Commission" with "Level 3" the moment the panel opens.
        GameObject levelGo = EnsureLabel(popup, "LevelLabel", "",
            new Vector2(0, 262), 400, 44, Gold);
        var level = levelGo.GetComponent<TMP_Text>();
        level.fontSize = 24;

        var so = new SerializedObject(panel);
        Set(so, "uiManager", ui);
        Set(so, "panelParent", root.gameObject);
        Set(so, "rowPrefab", rowPrefab);
        Set(so, "contentParent", content);
        Set(so, "emptyStateObject", empty);
        Set(so, "loadingIndicator", loading);
        Set(so, "totalEarnedText", total);
        Set(so, "levelText", level);
        Set(so, "closeButton", close);
        so.ApplyModifiedPropertiesWithoutUndo();

        Button menu = FindMenuButton("Commission");
        if (menu == null) { Fail("Menu button 'Commission' not found."); return false; }

        Repoint(menu, new UnityAction(panel.OpenPanel));
        return true;
    }

    // ---------------------------------------------------------------- parts
    /// <summary>
    /// Clone the existing mock-up row into a prefab so live rows match it
    /// exactly, rather than rebuilding the look a second time by hand.
    /// Cells are identified by x position, not by name: the mock-up named
    /// each cell after its own text ("4,200", "Week 10  (02 - 08 Mar)").
    /// </summary>
    static CommissionRow BuildRowPrefab(Transform content)
    {
        Transform source = null;
        foreach (Transform c in content)
            if (c.GetComponentsInChildren<TMP_Text>(true).Length >= 3) { source = c; break; }

        if (source == null) return null;

        GameObject temp = Object.Instantiate(source.gameObject);
        temp.name = "CommissionRow";

        List<TMP_Text> cells = temp.GetComponentsInChildren<TMP_Text>(true)
                                   .OrderBy(t => t.rectTransform.anchoredPosition.x)
                                   .ToList();
        if (cells.Count < 3) { Object.DestroyImmediate(temp); return null; }

        cells[0].name = "Player";
        cells[1].name = "Bet";
        cells[2].name = "Amount";
        cells[0].text = "Player";
        cells[1].text = "0";
        cells[2].text = "0";
        cells[0].richText = true;

        var row = temp.AddComponent<CommissionRow>();
        var so = new SerializedObject(row);
        Set(so, "playerText", cells[0]);
        Set(so, "baseText", cells[1]);
        Set(so, "amountText", cells[2]);
        so.ApplyModifiedPropertiesWithoutUndo();

        System.IO.Directory.CreateDirectory("Assets/Prefabs");
        GameObject saved = PrefabUtility.SaveAsPrefabAsset(temp, RowPrefabPath);
        Object.DestroyImmediate(temp);

        return saved == null ? null : saved.GetComponent<CommissionRow>();
    }

    /// <summary>The TotalBar's value cell - the right-hand one, not the label.</summary>
    static TMP_Text FindTotalValue(Transform popup)
    {
        Transform bar = popup.Find("TotalBar");
        if (bar == null) return null;

        return bar.GetComponentsInChildren<TMP_Text>(true)
                  .OrderBy(t => t.rectTransform.anchoredPosition.x)
                  .LastOrDefault();
    }

    static GameObject EnsureLabel(Transform parent, string name, string text,
                                  Vector2 pos, float w, float h, Color col)
    {
        Transform existing = parent.Find(name);
        if (existing != null) return existing.gameObject;

        var go = new GameObject(name, typeof(RectTransform));
        go.transform.SetParent(parent, false);

        var rt = (RectTransform)go.transform;
        rt.anchorMin = rt.anchorMax = rt.pivot = new Vector2(0.5f, 0.5f);
        rt.sizeDelta = new Vector2(w, h);
        rt.anchoredPosition = pos;

        var t = go.AddComponent<TextMeshProUGUI>();
        t.text = text;
        t.color = col;
        t.fontSize = 30;
        t.alignment = TextAlignmentOptions.Center;
        t.raycastTarget = false;
        return go;
    }

    static void Rename(Transform parent, string from, string to)
    {
        Transform t = parent.Find(from);
        if (t == null) return;
        t.name = to;
        var label = t.GetComponent<TMP_Text>();
        if (label != null) label.text = to;
    }

    /// <summary>Drop every existing persistent call and add this one.</summary>
    static void Repoint(Button b, UnityAction call)
    {
        for (int i = b.onClick.GetPersistentEventCount() - 1; i >= 0; i--)
            UnityEventTools.RemovePersistentListener(b.onClick, i);

        UnityEventTools.AddVoidPersistentListener(b.onClick, call);
    }

    static Button FindMenuButton(string name)
    {
        foreach (Button b in Resources.FindObjectsOfTypeAll<Button>())
        {
            if (b.name != name) continue;
            if (b.gameObject.scene.IsValid()) return b;
        }
        return null;
    }

    static void Set(SerializedObject so, string field, Object value)
    {
        SerializedProperty p = so.FindProperty(field);
        if (p != null) p.objectReferenceValue = value;
    }

    static GameObject FindRoot(string name)
    {
        foreach (GameObject go in SceneManager.GetActiveScene().GetRootGameObjects())
            if (go.name == name) return go;
        return null;
    }

    static void EditorSceneManagerMarkDirty()
    {
        UnityEditor.SceneManagement.EditorSceneManager.MarkSceneDirty(
            SceneManager.GetActiveScene());
    }

    static void Fail(string msg) => Debug.LogError("[RealBingo] " + msg);
}
