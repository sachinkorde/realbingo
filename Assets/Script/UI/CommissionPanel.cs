using TMPro;
using UnityEngine;
using UnityEngine.UI;
using RealBingo.Localization;

/// <summary>
/// "Commission" screen: the MLM ledger - every cut this player earned from a
/// bet placed by someone in their downline.
///
/// Deliberately the same shape as MyReferralsPanel (open -> clear -> load ->
/// build rows, with explicit empty and loading states) so the two panels
/// behave identically and there is only one pattern to maintain.
///
/// SETUP
///   1. Wire the "Commission" menu button to OpenPanel.
///   2. Content needs a Vertical Layout Group + Content Size Fitter
///      (Vertical Fit = Preferred Size), same as My Referrals.
/// </summary>
public class CommissionPanel : MonoBehaviour
{
    [Header("Cross-reference (optional — closes other panels on open)")]
    [SerializeField] private UIManager uiManager;

    [Header("Panel root")]
    [SerializeField] private GameObject panelParent;

    [Header("List")]
    [SerializeField] private CommissionRow rowPrefab;
    [SerializeField] private Transform contentParent;

    [Header("Empty / loading state")]
    [SerializeField] private GameObject emptyStateObject;
    [SerializeField] private GameObject loadingIndicator;

    [Header("Totals")]
    [SerializeField] private TMP_Text totalEarnedText;
    [SerializeField] private TMP_Text levelText;

    [SerializeField] private Button closeButton;

    private void Awake()
    {
        if (closeButton != null) closeButton.onClick.AddListener(ClosePanel);
    }

    /// <summary>Wire this to the "Commission" menu button.</summary>
    public void OpenPanel()
    {
        if (panelParent == null) return;

        uiManager?.CloseAllPanels();
        panelParent.SetActive(true);
        LoadCommissions();
    }

    public void ClosePanel()
    {
        if (panelParent != null) panelParent.SetActive(false);
    }

    private void LoadCommissions()
    {
        if (APIManager.Instance == null)
        {
            Toast.Error(L.T("error.connect_failed"));
            return;
        }

        SetLoading(true);
        SetEmptyState(false);
        ClearRows();

        APIManager.Instance.GetCommissionList((ok, message, data) =>
        {
            if (this == null) return;   // scene unloaded while the request was in flight
            SetLoading(false);

            if (!ok || data == null)
            {
                Toast.Error(string.IsNullOrEmpty(message) ? "Could not load your commission." : message);
                return;
            }

            if (totalEarnedText != null) totalEarnedText.text = data.total_mlm_earned ?? "0";
            if (levelText != null) levelText.text = $"Level {data.mlm_level}";

            CommissionItem[] rows = data.commissions ?? System.Array.Empty<CommissionItem>();

            if (rows.Length == 0)
            {
                SetEmptyState(true);
                return;
            }

            BuildRows(rows);
        });
    }

    private void BuildRows(CommissionItem[] items)
    {
        if (rowPrefab == null || contentParent == null) return;

        foreach (CommissionItem item in items)
        {
            CommissionRow row = Instantiate(rowPrefab, contentParent);
            row.SetData(item);
        }
    }

    private void ClearRows()
    {
        if (contentParent == null) return;

        foreach (Transform child in contentParent)
            Destroy(child.gameObject);
    }

    private void SetEmptyState(bool show)
    {
        if (emptyStateObject != null) emptyStateObject.SetActive(show);
    }

    private void SetLoading(bool loading)
    {
        if (loadingIndicator != null) loadingIndicator.SetActive(loading);
    }
}
