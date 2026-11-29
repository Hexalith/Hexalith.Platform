namespace Hexalith.Platform.Composition;

using Hexalith.Builds.Tooling.Runtime;

/// <summary>Supplies the Builds writer-protocol cutover with a realm-signed operator token whose only grant is the global-administrator role.</summary>
/// <remarks>Registered only when the generated realm is active. The cutover never falls back to the runner key while it is registered.</remarks>
/// <param name="realmOperator">The generated realm's operator client.</param>
/// <param name="transport">The Development package realm checks that must pass before the operator sends credentials.</param>
internal sealed class PlatformRealmOperatorTokenSource(PlatformRealmOperator realmOperator, PlatformRealmTransport? transport = null) : ICompositionOperatorTokenSource
{
    /// <inheritdoc />
    public string OperatorName => PlatformRealmOperator.ClientId;

    /// <inheritdoc />
    public async Task<string> CreateGlobalAdministratorTokenAsync(CancellationToken cancellationToken)
    {
        if (transport is not null) await transport.WaitForVerificationAsync(cancellationToken).ConfigureAwait(false);
        return await realmOperator.TokenAsync([PlatformOperatorGrant.GlobalAdministrator], cancellationToken).ConfigureAwait(false);
    }
}
