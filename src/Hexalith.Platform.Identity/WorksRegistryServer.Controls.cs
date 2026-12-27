namespace Hexalith.Platform.Identity;

using System.Net;
using System.Net.Http.Json;
using Hexalith.EventStore.Contracts.Commands;
using Hexalith.EventStore.Contracts.Streams;
using static WorksRegistryEnrollment;

public sealed partial class WorksRegistryServer
{
    internal sealed class OwnershipUnavailable() : InvalidOperationException("Registry accepted-status-unavailable.");

    internal WorksRegistryStart Selection => RunAuthority?.Selection ?? throw Denied();

    // Stop access immediately, but retain the pinned evidence and revocation
    // callback until the manager has drained and reconciled the command.
    internal async Task RetireCallerAsync()
    {
        await _shutdown.CancelAsync().ConfigureAwait(false);
        await _gate.WaitAsync().ConfigureAwait(false);
        try { ClearSession(); }
        finally { _gate.Release(); }
    }

    // On the second handover the original pinned inode is still in our custody.
    // Prove the old access fails the new signature policy before admitting login.
    private async Task RejectStaleAsync(CancellationToken token)
    {
        if (Selection.Number != 2 || _started || _active is not null || _refresh is not null) throw Denied();
        await _approval.RequireCurrentAsync(null, token).ConfigureAwait(false);
        string previous = _file.ReadAccess();
        try { await _approval.ValidateClaimsAsync(previous).ConfigureAwait(false); }
        catch (InvalidOperationException)
        {
            _file.Verify();
            return;
        }
        throw Denied();
    }

    internal Task<StreamReadPage> ReadSingleAsync(string aggregate, long cursor, CancellationToken cancellation) =>
        GuardAsync(token => PageAsync("work", aggregate, cursor, 1, token), cancellation);

    internal enum Control { Excluded, Parented, OtherDomain, OtherOperation, OtherStream, UnrelatedPoll, OtherTenant, ForgedHeader }

    // Only the confidential host can run these probes. They cannot select a destination,
    // a bearer, a header value, a tenant or a permitted mutation.
    internal Task<int> DenyAsync(Control control, SubmitCommandRequest? owner, CancellationToken cancellation) =>
        GuardAsync(async token =>
        {
            var start = Selection;
            var tenant = _approval.Tenant;
            using var request = new HttpRequestMessage();
            request.Method = HttpMethod.Post;
            switch (control)
            {
                case Control.Excluded:
                case Control.Parented:
                case Control.OtherDomain:
                case Control.OtherOperation:
                    if (owner is null || owner.Tenant != tenant || owner.Extensions is not null
                        || owner.IdempotencyKey is not null || owner.CorrelationId is not null
                        || owner.Domain == "work" && owner.AggregateId != start.TaskId
                            && owner.AggregateId != start.ParentId && owner.AggregateId != start.ChildId
                        || owner.Domain == "work-tree" && owner.AggregateId != "registry"
                        || owner.Domain is not ("work" or "work-tree")) throw Denied();
                    var body = control switch
                    {
                        Control.Excluded when owner.CommandType is "QueueWorkItem" or "SuspendWorkItem"
                            or "ResumeWorkItem" or "CompleteWorkItem" or "ReportProgress" or "ReEstimate"
                            or "RescheduleWorkItem" or "LinkConversation" or "CancelWorkItem" or "RejectWorkItem"
                            or "ExpireWorkItem" or "AdmitChild" or "RecordChildConflict" or "ReserveWorkTreeEdge" or "AuthorizeChildCreation"
                            or "AttachWorkTreeEdge" or "SpawnChild" => owner,
                        Control.Parented when owner.CommandType == "CreateWorkItem" && owner.AggregateId == start.ChildId
                            && owner.Payload.GetProperty("Parent").ValueKind == System.Text.Json.JsonValueKind.Object => owner,
                        Control.OtherDomain => owner with { Domain = "other" },
                        Control.OtherOperation => owner with { CommandType = "OtherOperation" },
                        _ => throw Denied(),
                    };
                    request.RequestUri = new(_gateway, "api/v1/commands");
                    request.Content = JsonContent.Create(body);
                    break;
                case Control.UnrelatedPoll:
                    request.Method = HttpMethod.Get;
                    request.RequestUri = new(_gateway, "api/v1/commands/status/unrelated");
                    request.Headers.Add("X-Hexalith-Tenant", tenant);
                    break;
                case Control.OtherTenant:
                case Control.OtherStream:
                case Control.ForgedHeader:
                    request.RequestUri = new(_gateway, "api/v1/streams/read");
                    request.Content = JsonContent.Create(new StreamReadRequest(
                        control == Control.OtherTenant ? "sdk415-tree-other" : tenant, "work",
                        control == Control.OtherStream ? "unrelated" : start.TaskId));
                    if (control == Control.ForgedHeader) request.Headers.Add("X-Hexalith-Surface", "ui");
                    break;
                default: throw Denied();
            }
            using var response = await SendCurrentAsync(request, token).ConfigureAwait(false);
            var expected = control == Control.ForgedHeader ? HttpStatusCode.Unauthorized : HttpStatusCode.Forbidden;
            if (response.StatusCode != expected) throw Denied();
            return (int)expected;
        }, cancellation);
}
