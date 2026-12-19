using System.IO.Pipes;
using System.Runtime.CompilerServices;

using Hexalith.EventStore.Client.Reminders;
using Hexalith.EventStore.Contracts.Effects;
using Hexalith.EventStore.ServiceDefaults.Authentication;

[assembly: InternalsVisibleTo("Hexalith.Platform.Works.Tests")]

namespace Hexalith.Platform.Works.Runtime;

/// <summary>Requests a fresh delegation for the exact submission. Works never holds the signing key.</summary>
internal sealed class WorksDelegationProvider(IWorkloadAssertionIssuer issuer, string pipe, string tenant)
    : IReminderDelegationTokenProvider
{
    /// <inheritdoc/>
    public async Task<string?> GetDelegationTokenAsync(ReminderDelegationRequest request,
        CancellationToken cancellationToken = default)
    {
        if (!WorksDelegationChannel.Allows(request, tenant)) return null;
        using var deadline = CancellationTokenSource.CreateLinkedTokenSource(cancellationToken);
        deadline.CancelAfter(TimeSpan.FromSeconds(10));
        try
        {
            CancellationToken token = deadline.Token;
            string? assertion = await issuer.IssueAsync(new WorkloadAssertionRequest(
                "eventstore", EventStoreWorkloadOperations.TrustedEffect), token).ConfigureAwait(false);
            if (string.IsNullOrWhiteSpace(assertion)) return null;

            using var client = new NamedPipeClientStream(".", pipe, PipeDirection.InOut,
                PipeOptions.Asynchronous | PipeOptions.CurrentUserOnly);
            await client.ConnectAsync(token).ConfigureAwait(false);
            await WorksDelegationChannel.WriteAsync(client, assertion,
                EventStoreWorkloadAuthenticationDefaults.MaximumAssertionLength + 2, token).ConfigureAwait(false);
            await WorksDelegationChannel.WriteAsync(client, request, TrustedEffectSubmitRequest.MaximumBodyBytes, token)
                .ConfigureAwait(false);
            return await WorksDelegationChannel.ReadAsync<string>(client, 16386, token).ConfigureAwait(false);
        }
        catch (Exception ex) when (ex is IOException or TimeoutException or System.Text.Json.JsonException
            || ex is OperationCanceledException && !cancellationToken.IsCancellationRequested)
        {
            return null;
        }
    }
}
