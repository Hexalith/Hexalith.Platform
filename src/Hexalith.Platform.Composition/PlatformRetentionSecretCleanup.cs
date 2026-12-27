namespace Hexalith.Platform.Composition;

using Aspire.Hosting;
using Aspire.Hosting.Eventing;
using Aspire.Hosting.Lifecycle;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Options;

/// <summary>Removes temporary private keys and credentials for a retention-profile run once its consumers stop or the host disposes.</summary>
internal sealed class PlatformRetentionSecretCleanup : IHostedService, IDistributedApplicationEventingSubscriber, IConfigureOptions<HostOptions>, IDisposable
{
    private readonly PlatformRetentionProfile _profile;
    private readonly CancellationTokenRegistration _stoppedRegistration;
    private int _disposed;

    internal PlatformRetentionSecretCleanup(PlatformRetentionProfile profile, IHostApplicationLifetime? lifetime)
    {
        ArgumentNullException.ThrowIfNull(profile);
        _profile = profile;
        _stoppedRegistration = lifetime?.ApplicationStopped.Register(_profile.CleanupTemporarySecrets) ?? default;
    }

    /// <inheritdoc />
    public void Configure(HostOptions options) { }

    /// <inheritdoc />
    public Task StartAsync(CancellationToken cancellationToken) => Task.CompletedTask;

    /// <inheritdoc />
    public Task StopAsync(CancellationToken cancellationToken) => Task.CompletedTask;

    /// <inheritdoc />
    public Task SubscribeAsync(IDistributedApplicationEventing eventing, DistributedApplicationExecutionContext executionContext, CancellationToken cancellationToken)
        => Task.CompletedTask;

    /// <inheritdoc />
    public void Dispose()
    {
        if (Interlocked.Exchange(ref _disposed, 1) != 0) return;
        _stoppedRegistration.Dispose();
        _profile.CleanupTemporarySecrets();
    }
}
