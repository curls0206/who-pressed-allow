using Presence.Enforcement;
using Presence.Policy;

namespace Presence.Tests;

public class PromptEnforcerTests
{
    private readonly PromptEnforcer _enforcer = new();

    [Fact]
    public void Decide_HumanOnlyTier_AlwaysEscalates_RegardlessOfProvenance()
    {
        var policy = PolicyCatalog.Classify(DialogKind.UacConsent);

        var withoutSignal = _enforcer.Decide(policy, provenance: null);
        var withInjectedSignal = _enforcer.Decide(policy, new ProvenanceSignal(
            Injected: true, InjectedFromLowerIl: false, ObservedAtUtc: DateTimeOffset.UtcNow, Source: "test"));

        // 誠實限制（DESIGN.md §4）：MVP 沒有頻外確認通道，H 級不管有沒有輸入來源訊號都要升級，
        // 不能因為「看起來像人按的」就放行——那正是這個分級存在的理由。
        Assert.Equal(EnforcementAction.Escalate, withoutSignal.Action);
        Assert.Equal(EnforcementAction.Escalate, withInjectedSignal.Action);
    }

    [Fact]
    public void Decide_ConditionalDelegationTier_Allows()
    {
        var policy = PolicyCatalog.Classify(DialogKind.FirewallAllow);

        var decision = _enforcer.Decide(policy, provenance: null);

        Assert.Equal(EnforcementAction.Allow, decision.Action);
    }

    [Fact]
    public void Decide_DelegableTier_Allows()
    {
        var policy = new PromptPolicy(DialogKind.Unknown, PolicyTier.Delegable, "test fixture");

        var decision = _enforcer.Decide(policy, provenance: null);

        Assert.Equal(EnforcementAction.Allow, decision.Action);
    }

    [Fact]
    public void Decide_MissingProvenanceSignal_IsNotedButDoesNotBlockConditionalTier()
    {
        var policy = PolicyCatalog.Classify(DialogKind.FirewallAllow);

        var decision = _enforcer.Decide(policy, provenance: null);

        Assert.Equal(EnforcementAction.Allow, decision.Action);
        Assert.Contains("無可用的輸入來源訊號", decision.Reason);
    }

    [Fact]
    public void Decide_ProvenanceWithoutInjectedFlag_DoesNotFlipToEscalate()
    {
        // T3/T4 的合成輸入本來就不會帶 injected 旗標（DESIGN.md §4）；如果這個測試失敗，
        // 代表 Enforcer 開始把「沒看到旗標」誤當成「人在場」的證據，是個危險的回歸。
        var policy = PolicyCatalog.Classify(DialogKind.FirewallAllow);
        var signal = new ProvenanceSignal(
            Injected: false, InjectedFromLowerIl: false, ObservedAtUtc: DateTimeOffset.UtcNow, Source: "test");

        var decision = _enforcer.Decide(policy, signal);

        Assert.Equal(EnforcementAction.Allow, decision.Action);
    }
}
