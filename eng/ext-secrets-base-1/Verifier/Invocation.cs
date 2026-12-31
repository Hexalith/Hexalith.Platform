using Hexalith.Platform.Secrets.Runtime;

namespace SecretsVerifier;

/// <summary>One externally authenticated workload scope with exclusive expiry.</summary>
internal sealed class Invocation(OperationalCaller caller, DateTimeOffset expires, TimeProvider clock) : IOperationalCallerSource
{
    /// <inheritdoc/>
    public OperationalCaller? Current => clock.GetUtcNow() < expires ? caller : null;
}
