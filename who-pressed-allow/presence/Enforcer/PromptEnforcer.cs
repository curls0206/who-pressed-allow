using Presence.Policy;

namespace Presence.Enforcement;

/// <summary>
/// 依 <see cref="PromptPolicy"/> 分級＋輔助的 <see cref="ProvenanceSignal"/> 決定放行、拒絕或升級。
/// 對應 DESIGN.md §5.2：H 級必須走 agent 無法操作的通道確認；本 MVP（§5.3）沒有實作該通道
/// （OutOfBandConfirm/ 僅設計、不實作），所以 H 一律 Escalate，並在 Reason 說明原因。
/// 誠實限制（見 M5 評測）：Escalate 只是回傳判定結果並寫入稽核紀錄，不會攔截或阻擋
/// 任何實際的點擊/輸入——沒有頻外確認通道時，對實際繞過沒有攔截效果。
/// </summary>
public sealed class PromptEnforcer
{
    public EnforcementDecision Decide(PromptPolicy policy, ProvenanceSignal? provenance)
    {
        return policy.Tier switch
        {
            PolicyTier.HumanOnly => new EnforcementDecision(
                EnforcementAction.Escalate,
                $"H 級提示（{policy.Rationale}）：MVP 未實作頻外確認通道（配對手機／Windows Hello，" +
                "見 DESIGN.md §5.2、§5.3「不做」），agent 不得代按，升級為需要人工確認。"),

            PolicyTier.ConditionalDelegation => new EnforcementDecision(
                EnforcementAction.Allow,
                $"C 級提示（{policy.Rationale}）：已預先授權範圍，允許 agent 操作並寫入稽核紀錄。" +
                DescribeProvenance(provenance)),

            PolicyTier.Delegable => new EnforcementDecision(
                EnforcementAction.Allow,
                $"D 級提示（{policy.Rationale}）：可委託，允許並全程記錄。" +
                DescribeProvenance(provenance)),

            _ => new EnforcementDecision(EnforcementAction.Escalate, "未知分級，預設升級。"),
        };
    }

    private static string DescribeProvenance(ProvenanceSignal? provenance)
    {
        if (provenance is null)
        {
            return " 無可用的輸入來源訊號（InputProvenance 未啟動，或此次點擊未落在時間/位置窗內）。";
        }

        // 誠實限制（DESIGN.md §4）：injected=false 不代表人在場——T3/T4 的合成輸入
        // 在軟體層看起來就是真實輸入。這裡只記錄訊號，不據此升高或降低判定。
        return provenance.Injected || provenance.InjectedFromLowerIl
            ? $" 輸入來源訊號：偵測到 SendInput 等使用者層注入旗標（來源：{provenance.Source}）。"
            : $" 輸入來源訊號：未偵測到使用者層注入旗標（來源：{provenance.Source}；" +
              "VM/遠端層或實體 HID 模擬器的輸入本來就不會帶旗標，此訊號不能證明人在場）。";
    }
}
