#if HEXALITH_WORKS_REGISTRY
namespace Hexalith.Platform.Works.Tests;

using Hexalith.EventStore.Contracts.Effects;
using Hexalith.EventStore.Server.Commands;

/// <summary>Any attempt to enroll retention, sign a gateway proof or route is a test failure.</summary>
internal sealed class WorksDelegationDenialBoundary : ITrustedEffectRetentionGate,
    ITrustedEffectGatewayProof, ITrustedEffectRouter
{
    private int _unexpected;

    /// <summary>Gets the number of calls beyond the denial boundary.</summary>
    internal int Unexpected => Volatile.Read(ref _unexpected);

    /// <inheritdoc/>
    public Task ValidateAsync(EffectIdentity identity, CancellationToken cancellationToken) => throw UnexpectedCall();

    /// <inheritdoc/>
    public Task CompleteAsync(EffectIdentity identity, CancellationToken cancellationToken) => throw UnexpectedCall();

    /// <inheritdoc/>
    public Task<string> SignAsync(TrustedEffectAdmission admission, CancellationToken cancellationToken) => throw UnexpectedCall();

    /// <inheritdoc/>
    public Task ValidateAsync(TrustedEffectAdmission admission, string proof, CancellationToken cancellationToken)
        => throw UnexpectedCall();

    /// <inheritdoc/>
    public Task<TrustedEffectResult> RouteAsync(TrustedEffectSubmission submission, TrustedEffectContext context,
        string gatewayProof, CancellationToken cancellationToken) => throw UnexpectedCall();

    private Exception UnexpectedCall()
    {
        Interlocked.Increment(ref _unexpected);
        return new InvalidOperationException("Unauthorized operation reached a privileged service.");
    }
}
#endif
