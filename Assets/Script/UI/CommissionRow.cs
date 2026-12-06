using TMPro;
using UnityEngine;

/// <summary>
/// One row in the Commission list. Display only, same shape as ReferralRow.
///
/// The mock-up this panel was built from had PERIOD / VOLUME / COMMISSION
/// columns (weekly totals). The server does not aggregate by week - it
/// returns one entry per commission event, each naming the downline player
/// whose bet produced it - so the columns are PLAYER / BET / COMMISSION.
/// Showing invented weekly buckets would have meant inventing the numbers.
/// </summary>
public class CommissionRow : MonoBehaviour
{
    [SerializeField] private TMP_Text playerText;   // who placed the bet
    [SerializeField] private TMP_Text baseText;     // the bet, and this player's rate
    [SerializeField] private TMP_Text amountText;   // what they earned from it

    public void SetData(CommissionItem item)
    {
        if (item == null) return;

        if (playerText != null)
        {
            string who = string.IsNullOrEmpty(item.player_name) ? "Player" : item.player_name;
            string when = FormatDate(item.created_at);
            playerText.text = string.IsNullOrEmpty(when) ? who : $"{who}\n<size=70%>{when}</size>";
        }

        if (baseText != null)
        {
            string pct = Trim(item.percentage);
            baseText.text = string.IsNullOrEmpty(pct)
                ? Trim(item.base_amount)
                : $"{Trim(item.base_amount)}  ({pct}%)";
        }

        if (amountText != null) amountText.text = Trim(item.amount);
    }

    /// <summary>"4200.00" reads better as "4200"; decimals are kept when they matter.</summary>
    private static string Trim(string decimalString)
    {
        if (string.IsNullOrEmpty(decimalString)) return "";
        if (!decimalString.Contains(".")) return decimalString;

        string t = decimalString.TrimEnd('0').TrimEnd('.');
        return string.IsNullOrEmpty(t) ? "0" : t;
    }

    private static string FormatDate(string iso)
    {
        if (string.IsNullOrEmpty(iso)) return "";

        return System.DateTime.TryParse(iso, out System.DateTime parsed)
            ? parsed.ToString("dd MMM, HH:mm")
            : iso;
    }
}
