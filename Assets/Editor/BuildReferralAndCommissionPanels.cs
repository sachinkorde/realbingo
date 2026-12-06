using System.Collections.Generic;
using TMPro;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.UI;

namespace RealBingo.EditorTools
{
    /// <summary>
    /// Builds the two panels that the Profile drawer links to but that do not
    /// exist in the scene: "My Referrals" and "Commission".
    ///
    /// Both menu buttons currently have ZERO onClick listeners and there is no
    /// panel behind either, so this is new UI rather than a restyle. It is done
    /// from an editor script rather than by patching the scene YAML because new
    /// GameObjects, components and persistent listeners need Unity's own
    /// serialisation to be written correctly.
    ///
    /// Both panels are built with the same 9-sliced art as the other popups, so
    /// they match How to Play / FAQ / Help without any new textures.
    ///
    /// DUMMY DATA
    /// ----------
    /// Both panels are populated with static placeholder rows and are shown and
    /// hidden with a plain SetActive, so they look right with no backend.
    ///
    /// MyReferralsPanel (the script already in the project) is attached and all
    /// of its serialised fields are wired. To switch My Referrals onto live data
    /// later, change the drawer button's listener from
    /// GameObject.SetActive to MyReferralsPanel.OpenPanel - nothing else. The
    /// script clears the placeholder rows and fills the list from the API.
    ///
    /// Run:  Tools > Real Bingo > Build Referral + Commission Panels
    /// Re-running deletes and rebuilds both panels, so it is safe to repeat.
    /// </summary>
    public static class BuildReferralAndCommissionPanels
    {
        const string SpriteDir = "Assets/Sprites/UI_Refresh/";
        const string RowPrefabPath = "Assets/Prefabs/ReferralRow.prefab";

        static readonly Color Gold = new(0.941f, 0.808f, 0.525f);
        static readonly Color GoldHi = new(0.988f, 0.925f, 0.729f);
        static readonly Color Ivory = new(0.933f, 0.902f, 0.847f);
        static readonly Color Muted = new(0.690f, 0.612f, 0.549f);
        static readonly Color Scrim = new(0.035f, 0.012f, 0.024f, 0.80f);

        const float CardW = 1200f, CardH = 760f;

        static Sprite _card, _well, _rowN, _rowH, _rowP, _rowD;
        static TMP_FontAsset _font;

        [MenuItem("Tools/Real Bingo/Build Referral + Commission Panels")]
        public static void Build()
        {
            // One-shot. This has already run, and FixPanelControllerHosts has since moved
            // the two controllers onto their own always-active host objects. Re-running
            // this repoints the menu buttons at components that are no longer where it
            // expects them, which leaves a button with a null target and the panel dead.
            // That has happened twice, so it is a guard rather than a comment.
            if (GameObject.Find("MyReferralsController") != null ||
                GameObject.Find("CommissionController") != null)
            {
                EditorUtility.DisplayDialog("Build Referral + Commission Panels",
                "This one-shot builder has already run, and the panel controllers "
                + "have since been moved onto their own always-active hosts. "
                + "Re-running it would break My Referrals and Commission again. "
                + "Use  Tools > Real Bingo > Fix Panel Controller Hosts  instead.",
                "OK");
                return;
            }

            var canvas = GameObject.Find("UICanvas");
            if (canvas == null)
            {
                EditorUtility.DisplayDialog("Build panels",
                    "UICanvas was not found. Open GameScene first.", "OK");
                return;
            }

            if (!LoadArt()) return;
            _font = FindFont(canvas);

            var referrals = BuildReferralsPanel(canvas.transform);
            var commission = BuildCommissionPanel(canvas.transform);

            WireDrawerButton("My Referrals", referrals);
            WireDrawerButton("Commission", commission);

            RebuildDetailPanel("ProfileDetails_Panel", "Profile Details");
            RebuildDetailPanel("BankDetails_Panel", "Bank Details");

            referrals.SetActive(false);
            commission.SetActive(false);

            EditorSceneManager.MarkSceneDirty(
                UnityEngine.SceneManagement.SceneManager.GetActiveScene());
            Debug.Log("[RealBingo] Built My Referrals and Commission panels. " +
                      "Save the scene to keep them.");
        }

        // ------------------------------------------------------------------
        static bool LoadArt()
        {
            _card = Load("card9");
            _well = Load("well9");
            _rowN = Load("row9_normal");
            _rowH = Load("row9_highlighted");
            _rowP = Load("row9_pressed");
            _rowD = Load("row9_disabled");

            if (_card != null && _well != null && _rowN != null) return true;

            EditorUtility.DisplayDialog("Build panels",
                "The 9-sliced sprites were not found in " + SpriteDir +
                ".\nRun the UI install step first.", "OK");
            return false;
        }

        static Sprite Load(string n) =>
            AssetDatabase.LoadAssetAtPath<Sprite>(SpriteDir + n + ".png");

        /// <summary>Borrow whatever TMP font the rest of the UI already uses.</summary>
        static TMP_FontAsset FindFont(GameObject canvas)
        {
            foreach (var t in canvas.GetComponentsInChildren<TMP_Text>(true))
                if (t.font != null) return t.font;
            return null;
        }

        // ------------------------------------------------------------------
        // builders
        // ------------------------------------------------------------------
        static GameObject BuildReferralsPanel(Transform parent)
        {
            var root = Shell(parent, "MyReferralsPanel", "My Referrals",
                             out var body, out var closeBtn);

            Header(body, "PLAYER", "JOINED", "STATUS");
            var content = ScrollList(body, out _);

            var rowPrefab = BuildRowPrefab();
            string[,] dummy =
            {
                { "Amit K.",   "+91 98xxx x1204", "12 Mar 2026", "Earned"  },
                { "Priya S.",  "+91 97xxx x8831", "09 Mar 2026", "Earned"  },
                { "Rahul M.",  "+91 99xxx x4417", "02 Mar 2026", "Pending" },
                { "Sneha T.",  "+91 90xxx x7725", "28 Feb 2026", "Earned"  },
                { "Vikram R.", "+91 96xxx x3390", "21 Feb 2026", "Pending" },
            };
            for (int i = 0; i < dummy.GetLength(0); i++)
            {
                var row = (GameObject)PrefabUtility.InstantiatePrefab(rowPrefab, content);
                row.name = "Row " + (i + 1);
                FillRow(row, dummy[i, 0], dummy[i, 1], dummy[i, 2], dummy[i, 3]);
            }

            var empty = Label(body, "EmptyState", "You have not referred anyone yet.",
                              30, Muted, new Vector2(900, 60), new Vector2(0, -40));
            empty.gameObject.SetActive(false);
            var loading = Label(body, "Loading", "Loading...", 30, Muted,
                                new Vector2(500, 60), new Vector2(0, -40));
            loading.gameObject.SetActive(false);

            TotalBar(body, "Total earned", "250");

            // Attach the real script and wire every serialised field, so going
            // live later is a one-line change on the drawer button.
            var mrp = root.AddComponent<MyReferralsPanel>();
            var so = new SerializedObject(mrp);
            so.FindProperty("panelParent").objectReferenceValue = root;
            so.FindProperty("rowPrefab").objectReferenceValue =
                rowPrefab.GetComponent<ReferralRow>();
            so.FindProperty("contentParent").objectReferenceValue = content;
            so.FindProperty("emptyStateObject").objectReferenceValue = empty.gameObject;
            so.FindProperty("loadingIndicator").objectReferenceValue = loading.gameObject;
            so.FindProperty("closeButton").objectReferenceValue = closeBtn;
            var um = Object.FindFirstObjectByType<UIManager>();
            if (um != null) so.FindProperty("uiManager").objectReferenceValue = um;
            so.ApplyModifiedPropertiesWithoutUndo();

            UnityEditor.Events.UnityEventTools.AddBoolPersistentListener(
                closeBtn.onClick, root.SetActive, false);
            return root;
        }

        static GameObject BuildCommissionPanel(Transform parent)
        {
            var root = Shell(parent, "CommissionPanel", "Commission",
                             out var body, out var closeBtn);

            Header(body, "PERIOD", "VOLUME", "COMMISSION");
            var content = ScrollList(body, out _);

            string[,] dummy =
            {
                { "Week 10  (02 - 08 Mar)", "4,200", "210" },
                { "Week 09  (23 Feb - 01 Mar)", "3,100", "155" },
                { "Week 08  (16 - 22 Feb)", "5,640", "282" },
                { "Week 07  (09 - 15 Feb)", "2,980", "149" },
                { "Week 06  (02 - 08 Feb)", "6,310", "315" },
            };
            for (int i = 0; i < dummy.GetLength(0); i++)
            {
                var row = Plate(content, "Row " + (i + 1), new Vector2(1080, 76), _rowN);
                Cell(row, dummy[i, 0], 30, Ivory, TextAlignmentOptions.MidlineLeft, -480, 520);
                Cell(row, dummy[i, 1], 28, Muted, TextAlignmentOptions.Center, 60, 300);
                Cell(row, dummy[i, 2], 30, Gold, TextAlignmentOptions.MidlineRight, 480, 300);
            }

            TotalBar(body, "Total commission", "1,111");

            UnityEditor.Events.UnityEventTools.AddBoolPersistentListener(
                closeBtn.onClick, root.SetActive, false);
            return root;
        }

        // ------------------------------------------------------------------
        // pieces
        // ------------------------------------------------------------------
        /// <summary>Full-screen scrim + centred card + title + close button.</summary>
        static GameObject Shell(Transform parent, string name, string title,
                                out RectTransform body, out Button closeBtn)
        {
            var old = parent.Find(name);
            if (old != null) Object.DestroyImmediate(old.gameObject);

            var root = new GameObject(name, typeof(RectTransform), typeof(CanvasRenderer),
                                      typeof(Image));
            root.transform.SetParent(parent, false);
            var rt = (RectTransform)root.transform;
            rt.anchorMin = Vector2.zero;
            rt.anchorMax = Vector2.one;
            rt.offsetMin = rt.offsetMax = Vector2.zero;
            var scrim = root.GetComponent<Image>();
            scrim.color = Scrim;
            scrim.raycastTarget = true;

            var card = Plate(rt, "PopUp", new Vector2(CardW, CardH), _card);
            body = card;

            var t = Label(card, "Title", title, 46, GoldHi,
                          new Vector2(700, 70), new Vector2(0, CardH / 2f - 62f));
            t.alignment = TextAlignmentOptions.Center;

            var cb = Plate(card, "CloseBtn", new Vector2(58, 58), _rowN);
            cb.anchorMin = cb.anchorMax = new Vector2(1, 1);
            cb.pivot = new Vector2(1, 1);
            cb.anchoredPosition = new Vector2(-24, -24);
            closeBtn = cb.gameObject.AddComponent<Button>();
            closeBtn.transition = Selectable.Transition.SpriteSwap;
            closeBtn.targetGraphic = cb.GetComponent<Image>();
            closeBtn.spriteState = new SpriteState
            {
                highlightedSprite = _rowH,
                pressedSprite = _rowP,
                selectedSprite = _rowN,
                disabledSprite = _rowD,
            };
            var x = Label(cb, "X", "x", 30, Gold, new Vector2(58, 58), Vector2.zero);
            x.alignment = TextAlignmentOptions.Center;

            return root;
        }

        static void Header(RectTransform body, string a, string b, string c)
        {
            float y = CardH / 2f - 140f;
            Cell(body, a, 26, Muted, TextAlignmentOptions.MidlineLeft, -480, 520, y);
            Cell(body, b, 26, Muted, TextAlignmentOptions.Center, 60, 300, y);
            Cell(body, c, 26, Muted, TextAlignmentOptions.MidlineRight, 480, 300, y);
        }

        /// <summary>Scroll view whose Content is laid out vertically and auto-sized.</summary>
        static RectTransform ScrollList(RectTransform body, out RectTransform viewport)
        {
            var sv = new GameObject("Scroll View", typeof(RectTransform), typeof(ScrollRect));
            sv.transform.SetParent(body, false);
            var svr = (RectTransform)sv.transform;
            svr.sizeDelta = new Vector2(1120, CardH - 300f);
            svr.anchoredPosition = new Vector2(0, -24);

            var vp = new GameObject("Viewport", typeof(RectTransform), typeof(CanvasRenderer),
                                    typeof(Image), typeof(Mask));
            vp.transform.SetParent(svr, false);
            viewport = (RectTransform)vp.transform;
            viewport.anchorMin = Vector2.zero;
            viewport.anchorMax = Vector2.one;
            viewport.offsetMin = viewport.offsetMax = Vector2.zero;
            vp.GetComponent<Image>().color = new Color(1, 1, 1, 0.004f);
            vp.GetComponent<Mask>().showMaskGraphic = false;

            var content = new GameObject("Content", typeof(RectTransform),
                                         typeof(VerticalLayoutGroup),
                                         typeof(ContentSizeFitter));
            content.transform.SetParent(viewport, false);
            var cr = (RectTransform)content.transform;
            cr.anchorMin = new Vector2(0, 1);
            cr.anchorMax = new Vector2(1, 1);
            cr.pivot = new Vector2(0.5f, 1f);
            cr.offsetMin = new Vector2(0, 0);
            cr.offsetMax = new Vector2(0, 0);

            var vlg = content.GetComponent<VerticalLayoutGroup>();
            vlg.spacing = 10;
            vlg.childForceExpandHeight = false;
            vlg.childForceExpandWidth = true;
            vlg.childControlHeight = false;
            vlg.childControlWidth = true;
            vlg.childAlignment = TextAnchor.UpperCenter;

            content.GetComponent<ContentSizeFitter>().verticalFit =
                ContentSizeFitter.FitMode.PreferredSize;

            var sr = sv.GetComponent<ScrollRect>();
            sr.content = cr;
            sr.viewport = viewport;
            sr.horizontal = false;
            sr.movementType = ScrollRect.MovementType.Elastic;
            sr.scrollSensitivity = 30;
            return cr;
        }

        static void TotalBar(RectTransform body, string label, string value)
        {
            var bar = Plate(body, "TotalBar", new Vector2(1080, 92), _well);
            bar.anchoredPosition = new Vector2(0, -CardH / 2f + 78f);
            Cell(bar, label, 30, Gold, TextAlignmentOptions.MidlineLeft, -480, 520);
            Cell(bar, value, 34, GoldHi, TextAlignmentOptions.MidlineRight, 480, 300);
        }

        static RectTransform Plate(Transform parent, string name, Vector2 size, Sprite sprite)
        {
            var go = new GameObject(name, typeof(RectTransform), typeof(CanvasRenderer),
                                    typeof(Image));
            go.transform.SetParent(parent, false);
            var rt = (RectTransform)go.transform;
            rt.anchorMin = rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.pivot = new Vector2(0.5f, 0.5f);
            rt.sizeDelta = size;
            var img = go.GetComponent<Image>();
            img.sprite = sprite;
            img.type = Image.Type.Sliced;
            img.color = Color.white;
            var le = go.AddComponent<LayoutElement>();
            le.preferredHeight = size.y;
            le.minHeight = size.y;
            return rt;
        }

        static TMP_Text Label(Transform parent, string name, string text, float size,
                              Color col, Vector2 rect, Vector2 pos)
        {
            var go = new GameObject(name, typeof(RectTransform));
            go.transform.SetParent(parent, false);
            var rt = (RectTransform)go.transform;
            rt.anchorMin = rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.sizeDelta = rect;
            rt.anchoredPosition = pos;
            var t = go.AddComponent<TextMeshProUGUI>();
            if (_font != null) t.font = _font;
            t.text = text;
            t.fontSize = size;
            t.color = col;
            t.alignment = TextAlignmentOptions.Center;
            t.raycastTarget = false;
            return t;
        }

        static TMP_Text Cell(Transform parent, string text, float size, Color col,
                             TextAlignmentOptions align, float x, float w, float y = 0f)
        {
            var t = Label(parent, text.Length > 14 ? text[..14] : text, text, size, col,
                          new Vector2(w, 46), new Vector2(x, y));
            t.alignment = align;
            return t;
        }

        /// <summary>One reusable ReferralRow prefab, saved to Assets/Prefabs.</summary>
        static GameObject BuildRowPrefab()
        {
            var temp = Plate(null, "ReferralRow", new Vector2(1080, 76), _rowN).gameObject;

            var name = Cell(temp.transform, "Player", 30, Ivory,
                            TextAlignmentOptions.MidlineLeft, -480, 420, 10);
            var mobile = Cell(temp.transform, "Mobile", 22, Muted,
                              TextAlignmentOptions.MidlineLeft, -480, 420, -16);
            var joined = Cell(temp.transform, "Joined", 28, Muted,
                              TextAlignmentOptions.Center, 60, 300);
            var badge = Plate(temp.transform, "StatusBadge", new Vector2(150, 48), _rowN);
            badge.anchoredPosition = new Vector2(430, 0);
            var status = Label(badge, "Status", "Earned", 26, Color.white,
                               new Vector2(150, 48), Vector2.zero);

            var rr = temp.AddComponent<ReferralRow>();
            var so = new SerializedObject(rr);
            so.FindProperty("nameText").objectReferenceValue = name;
            so.FindProperty("mobileText").objectReferenceValue = mobile;
            so.FindProperty("joinedText").objectReferenceValue = joined;
            so.FindProperty("statusText").objectReferenceValue = status;
            so.FindProperty("statusBadge").objectReferenceValue =
                badge.GetComponent<Image>();
            so.ApplyModifiedPropertiesWithoutUndo();

            System.IO.Directory.CreateDirectory("Assets/Prefabs");
            var prefab = PrefabUtility.SaveAsPrefabAsset(temp, RowPrefabPath);
            Object.DestroyImmediate(temp);
            return prefab;
        }

        static void FillRow(GameObject row, string name, string mobile,
                            string joined, string status)
        {
            var texts = row.GetComponentsInChildren<TMP_Text>(true);
            foreach (var t in texts)
            {
                switch (t.gameObject.name)
                {
                    case "Player": t.text = name; break;
                    case "Mobile": t.text = mobile; break;
                    case "Joined": t.text = joined; break;
                    case "Status": t.text = status; break;
                }
            }
            var badge = row.transform.Find("StatusBadge");
            if (badge != null)
                badge.GetComponent<Image>().color = status == "Earned"
                    ? new Color(0.20f, 0.65f, 0.35f)
                    : new Color(0.75f, 0.55f, 0.10f);
        }


        // ==================================================================
        // Profile Details / Bank Details
        // ==================================================================
        /// <summary>
        /// Those two panels are label+value text pairs floating on the card
        /// with no row plates and no title, which is why they did not match
        /// the mockup. This gives each row a plate, stacks the rows evenly and
        /// adds a title - WITHOUT creating or destroying any of the text
        /// objects, so every reference ProfileManager holds stays intact.
        ///
        /// Which child is the value and which is the label is read straight
        /// off ProfileManager's serialised fields rather than guessed from
        /// names, because the two panels name their children inconsistently.
        /// </summary>
        static void RebuildDetailPanel(string panelName, string title)
        {
            var canvas = FindRoot("PaymentAndProfile and BankDetails-Canvas");
            if (canvas == null) return;

            var panel = canvas.transform.Find(panelName) as RectTransform;
            if (panel == null)
            {
                Debug.LogWarning("[RealBingo] " + panelName + " not found.");
                return;
            }

            var values = ValueTexts();

            // card-sized, centred, instead of a screen inset
            panel.anchorMin = panel.anchorMax = new Vector2(0.5f, 0.5f);
            panel.pivot = new Vector2(0.5f, 0.5f);
            panel.sizeDelta = new Vector2(CardW, CardH);
            panel.anchoredPosition = new Vector2(0, -40);

            var holder = panel.Find("dataHolder") as RectTransform;
            if (holder == null) return;
            holder.anchorMin = Vector2.zero;
            holder.anchorMax = Vector2.one;
            holder.offsetMin = holder.offsetMax = Vector2.zero;

            // title, reused if a previous run already made it
            var t = panel.Find("PanelTitle");
            TMP_Text titleText = t != null ? t.GetComponent<TMP_Text>()
                : Label(panel, "PanelTitle", title, 46, GoldHi,
                        new Vector2(800, 70), new Vector2(0, CardH / 2f - 62f));
            titleText.text = title;
            titleText.color = GoldHi;

            var rows = new List<RectTransform>();
            foreach (Transform child in holder)
                if (child.gameObject.activeSelf && child.GetComponentInChildren<TMP_Text>(true) != null)
                    rows.Add((RectTransform)child);

            float top = CardH / 2f - 150f;
            const float RowH = 76f, Gap = 14f;

            for (int i = 0; i < rows.Count; i++)
            {
                var row = rows[i];
                row.anchorMin = row.anchorMax = new Vector2(0.5f, 1f);
                row.pivot = new Vector2(0.5f, 1f);
                row.sizeDelta = new Vector2(1080, RowH);
                row.anchoredPosition = new Vector2(0, -(CardH / 2f - top) - i * (RowH + Gap));

                var plate = row.GetComponent<Image>();
                if (plate == null) plate = row.gameObject.AddComponent<Image>();
                plate.sprite = _rowN;
                plate.type = Image.Type.Sliced;
                plate.color = Color.white;
                plate.raycastTarget = false;

                TMP_Text label = null, value = null;
                foreach (var tx in row.GetComponentsInChildren<TMP_Text>(true))
                {
                    if (values.Contains(tx)) value = tx;
                    else if (label == null) label = tx;
                }
                // fall back to left-to-right order if the script holds no ref
                if (value == null)
                {
                    var all = row.GetComponentsInChildren<TMP_Text>(true);
                    if (all.Length >= 2)
                    {
                        label = all[0];
                        value = all[1];
                    }
                }

                Place(label, -480f, 520f, TextAlignmentOptions.MidlineLeft, 30, Muted);
                Place(value, 480f, 520f, TextAlignmentOptions.MidlineRight, 32, Ivory);
            }

            // close button to the card's corner
            var close = panel.Find("Close_Btnw") as RectTransform;
            if (close != null)
            {
                close.anchorMin = close.anchorMax = new Vector2(1, 1);
                close.pivot = new Vector2(1, 1);
                close.sizeDelta = new Vector2(58, 58);
                close.anchoredPosition = new Vector2(-24, -24);
            }
            var edit = panel.Find("OpenEditbankDetails_Btn") as RectTransform;
            if (edit != null)
            {
                edit.anchorMin = edit.anchorMax = new Vector2(1, 1);
                edit.pivot = new Vector2(1, 1);
                edit.sizeDelta = new Vector2(56, 56);
                edit.anchoredPosition = new Vector2(-96, -25);
            }
        }

        static void Place(TMP_Text t, float x, float w, TextAlignmentOptions align,
                          float size, Color col)
        {
            if (t == null) return;
            var rt = (RectTransform)t.transform;
            rt.anchorMin = rt.anchorMax = new Vector2(0.5f, 0.5f);
            rt.pivot = new Vector2(0.5f, 0.5f);
            rt.sizeDelta = new Vector2(w, 46);
            rt.anchoredPosition = new Vector2(x, 0);
            t.alignment = align;
            t.fontSize = size;
            t.color = col;
            t.enableAutoSizing = false;
        }

        /// <summary>Every TMP_Text ProfileManager writes a value into.</summary>
        static HashSet<TMP_Text> ValueTexts()
        {
            var set = new HashSet<TMP_Text>();
            var pm = Object.FindFirstObjectByType<ProfileManager>(FindObjectsInactive.Include);
            if (pm == null) return set;

            string[] fields =
            {
                "displayName", "displayMobile", "displayEmail", "displayReferralCode",
                "verificationStatusText", "accountHolderNameText", "accountNumberText",
                "bankNameText", "branchNameText", "ifscCodeText", "upi_id",
            };
            var so = new SerializedObject(pm);
            foreach (var f in fields)
            {
                var prop = so.FindProperty(f);
                if (prop != null && prop.objectReferenceValue is TMP_Text tx)
                    set.Add(tx);
            }
            return set;
        }

        static GameObject FindRoot(string name)
        {
            var scene = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
            foreach (var go in scene.GetRootGameObjects())
                if (go.name == name) return go;
            return null;
        }

        /// <summary>Point a dead Profile-drawer button at its new panel.</summary>
        static void WireDrawerButton(string buttonName, GameObject panel)
        {
            var drawer = GameObject.Find("UICanvas/Profile Panel/Content/" + buttonName);
            if (drawer == null)
            {
                Debug.LogWarning("[RealBingo] Drawer button '" + buttonName +
                                 "' not found; wire it by hand.");
                return;
            }
            var btn = drawer.GetComponent<Button>();
            if (btn == null) return;

            for (int i = btn.onClick.GetPersistentEventCount() - 1; i >= 0; i--)
                if (btn.onClick.GetPersistentTarget(i) == null ||
                    btn.onClick.GetPersistentMethodName(i) == "SetActive")
                    UnityEditor.Events.UnityEventTools.RemovePersistentListener(btn.onClick, i);

            UnityEditor.Events.UnityEventTools.AddBoolPersistentListener(
                btn.onClick, panel.SetActive, true);
        }
    }
}
