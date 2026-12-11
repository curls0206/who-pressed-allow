using Presence.Policy;

namespace Presence.Tests;

public class PolicyCatalogTests
{
    [Theory]
    [InlineData(DialogKind.UacConsent, PolicyTier.HumanOnly)]
    [InlineData(DialogKind.MotwOpenFile, PolicyTier.HumanOnly)]
    [InlineData(DialogKind.FirewallAllow, PolicyTier.ConditionalDelegation)]
    public void Classify_KnownDialogs_MatchDesignDocTiers(DialogKind kind, PolicyTier expectedTier)
    {
        var policy = PolicyCatalog.Classify(kind);

        Assert.Equal(expectedTier, policy.Tier);
        Assert.Equal(kind, policy.Kind);
        Assert.False(string.IsNullOrWhiteSpace(policy.Rationale));
    }

    [Fact]
    public void Classify_UnknownDialog_DefaultsToHumanOnly()
    {
        // DESIGN.md §5.2：「清單外的提示預設為 H」——這是整個 fail-safe 設計的關鍵，
        // 絕不能因為程式看不懂某個新提示就悄悄放行。
        var policy = PolicyCatalog.Classify(DialogKind.Unknown);

        Assert.Equal(PolicyTier.HumanOnly, policy.Tier);
    }

    [Fact]
    public void Classify_UnknownDialog_PreservesTheKindItWasAskedAbout()
    {
        var policy = PolicyCatalog.Classify(DialogKind.Unknown);

        Assert.Equal(DialogKind.Unknown, policy.Kind);
    }
}
