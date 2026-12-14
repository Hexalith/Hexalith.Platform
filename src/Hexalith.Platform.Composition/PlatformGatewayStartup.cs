namespace Hexalith.Platform.Composition;

using Aspire.Hosting.ApplicationModel;
using Hexalith.Builds.Tooling.Runtime;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;

/// <summary>Runs the existing fresh-store protocol operation concurrently with local resource startup.</summary>
internal sealed class PlatformGatewayStartup : BackgroundService
{
    private readonly IServiceProvider _services;
    private readonly string _runId;
    private readonly string _signingKey;
    private readonly string? _workspace;

    internal PlatformGatewayStartup(
        IServiceProvider services,
        string runId,
        string signingKey,
        string? workspace = null,
        ICompositionOperatorTokenSource? tokenSource = null,
        TimeSpan? activationTimeout = null)
    {
        ArgumentNullException.ThrowIfNull(services);
        ArgumentException.ThrowIfNullOrWhiteSpace(runId);
        if (tokenSource is null && string.IsNullOrWhiteSpace(signingKey))
            throw new ArgumentException("Gateway writer-protocol cutover requires either an operator token source or a signing key.", nameof(signingKey));
        if (tokenSource is not null && !string.IsNullOrEmpty(signingKey))
            throw new ArgumentException("Gateway writer-protocol cutover cannot combine an operator token source with a symmetric signing key.", nameof(signingKey));
        TimeSpan timeout = activationTimeout ?? TimeSpan.FromMinutes(2);
        if (timeout <= TimeSpan.Zero || timeout.TotalMilliseconds > uint.MaxValue - 1)
            throw new ArgumentOutOfRangeException(nameof(activationTimeout), activationTimeout, "Gateway writer-protocol activation timeout must be positive and fit within a timer interval.");

        _services = services;
        _runId = runId;
        _signingKey = tokenSource is null ? signingKey : string.Empty;
        _workspace = workspace;
        TokenSource = tokenSource;
        ActivationTimeout = timeout;
    }

    internal ICompositionOperatorTokenSource? TokenSource { get; }

    internal bool UsesSigningKey => TokenSource is null;

    internal TimeSpan ActivationTimeout { get; }

    /// <inheritdoc />
    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        try
        {
            await CompositionWriterProtocolCutover.ActivateAsync(ResolveEndpointAsync, _runId, _signingKey, TokenSource, ActivationTimeout, stoppingToken).ConfigureAwait(false);
        }
        catch (Exception failure) when (!stoppingToken.IsCancellationRequested)
        {
            if (_workspace is not null)
                PlatformCompositionWorkspace.MarkFailed(_workspace, failure.Message, string.IsNullOrEmpty(_signingKey) ? null : [_signingKey]);
            throw;
        }
    }

    private async Task<Uri> ResolveEndpointAsync(CancellationToken cancellationToken)
    {
        DistributedApplicationModel model = _services.GetRequiredService<DistributedApplicationModel>();
        IResourceWithEndpoints gateway = model.Resources.OfType<IResourceWithEndpoints>().Single(resource => resource.Name == "eventstore");
        while (true)
        {
            EndpointReference? endpoint = gateway.GetEndpoints().SingleOrDefault(candidate => candidate.EndpointName == "http");
            if (endpoint is { IsAllocated: true }) return new Uri(endpoint.Url);
            await Task.Delay(TimeSpan.FromMilliseconds(250), cancellationToken).ConfigureAwait(false);
        }
    }
}
