namespace Hexalith.Platform.WorksRegistryHost;

using System.Net;
using System.Text.Json;
using Hexalith.EventStore.Authorization;
using Hexalith.EventStore.Contracts.Commands;
using Hexalith.EventStore.Contracts.Streams;
using Hexalith.Platform.Identity;
using Hexalith.Works.Server.Aggregates;
using static Hexalith.Platform.Identity.WorksRegistryEnrollment;
using Control = Hexalith.Platform.Identity.WorksRegistryServer.Control;
using Decision = Hexalith.EventStore.Authorization.RestrictedGatewayCase;

// The manager supplies the separately authenticated observer and negative controls.
// Neither interface is registered on a browser or gateway route.
internal enum IdentityControl
{
    OtherSubject, OtherEnrollment, WrongIssuer, WrongAudience, Expired, MissingSurface,
    DuplicateSurface, Agent, Service, ChainedService, AudienceOnly, Exchange, Revoked,
}

// A 401 alone cannot prove a policy decision when a private peer is down.
internal sealed record IdentityObservation(IdentityControl Control, int Status, bool Confirmed);

internal sealed record CallerRow(string CaseId, int Status, RestrictedGatewayEffects Effects);

// The observer lives outside the confidential server. The manager authenticates
// each checkpoint and reads the independent EventStore collector over its own channel.
internal sealed record CallerObserver(
    Func<Guid, int, int, CancellationToken, Task<bool>> Checkpoint,
    Func<Guid, int, CancellationToken, Task<bool>> WaitForChild,
    Func<int, CancellationToken, Task<IReadOnlyList<RestrictedGatewayEffects>?>> ReadStart,
    Func<CancellationToken, Task<IReadOnlyList<RestrictedGatewayEffects>?>> ReadPair);

internal sealed class RegistryCaller(Program host, CallerObserver observer,
    Func<IdentityControl, CancellationToken, Task<IdentityObservation>> exerciseIdentity) : IAsyncDisposable
{
    internal static async Task<RegistryCaller> PrepareAsync(WebApplicationBuilder builder,
        Func<IPAddress?> readLease, IReadOnlyCollection<string> sources, string evidence, CallerObserver observer,
        Func<IdentityControl, CancellationToken, Task<IdentityObservation>> exerciseIdentity, CancellationToken cancellation) =>
        new(await Program.PrepareAsync(builder, readLease, sources, evidence, cancellation), observer, exerciseIdentity);

    internal Task WaitForLoginAsync(CancellationToken cancellation) => host.Server.WaitForLoginAsync(cancellation);

    internal async Task RestartAsync(CancellationToken cancellation)
    {
        try
        {
            if (Interlocked.CompareExchange(ref _next, 0, -1) != -1) throw Denied();
            await host.RestartAsync(cancellation);
            Volatile.Write(ref _next, 2);
        }
        catch
        {
            await host.Server.RetireCallerAsync();
            throw;
        }
    }

    public ValueTask DisposeAsync() => host.DisposeAsync();

    private static readonly string[] Commands = [
        "CreateWorkItem", "AssignWorkItem", "ClaimWorkItem", "CreateWorkItem", "RequestChild",
        "QueueWorkItem", "SuspendWorkItem", "ResumeWorkItem", "CompleteWorkItem", "ReportProgress",
        "ReEstimate", "RescheduleWorkItem", "LinkConversation", "CancelWorkItem", "RejectWorkItem",
        "ExpireWorkItem", "AdmitChild", "RecordChildConflict", "ReserveWorkTreeEdge", "AuthorizeChildCreation",
        "AttachWorkTreeEdge", "SpawnChild", "CreateWorkItem", "CreateWorkItem",
    ];

    private const int PermittedInputs = 5;
    private static readonly int FirstParented = Commands.Length - 2;

    internal static IReadOnlyList<Decision> Cases { get; } = Array.AsReadOnly(new Decision[] {
        Decision.Submit, Decision.Poll, Decision.Page, // calibrate all channels before rotation
        Decision.Submit, Decision.Poll, Decision.Submit, Decision.Poll,
        Decision.Page, Decision.Page, Decision.Page,
        Decision.Submit, Decision.Poll, Decision.Page, Decision.Submit, Decision.Poll,
        Decision.Page, Decision.Page,
    }.Concat(Enumerable.Repeat(Decision.Deny, Commands.Length - PermittedInputs + 6 + Enum.GetValues<IdentityControl>().Length)).ToArray());

    private int _next = 1;
    private WorksRegistryStart? _first;
    private byte[]? _firstEffects;

    internal async Task<IReadOnlyList<CallerRow>> ExerciseAsync(int number, CancellationToken cancellation)
    {
        if (number is not (1 or 2) || Interlocked.CompareExchange(ref _next, 0, number) != number)
            throw Denied();
        try
        {
            var server = host.Server;
            var start = server.Selection;
            string prefix = $"q131-s{number}-";
            if (start.Number != number || start.Run.Tenant != RegistryUiCallerCases.Tenant
                || start.TaskId != prefix + "task" || start.ParentId != prefix + "parent"
                || start.ChildId != prefix + "child" || number == 2 && start.Run != _first?.Run) throw Denied();
            var owner = new RegistryUiCallerCases(start.Run.Subject).ForStart(number);
            if (!owner.Select(c => c.Command.GetType().Name).SequenceEqual(Commands)
                || owner.Select(c => c.MessageId).Distinct().Count() != Commands.Length
                || owner.Where((c, i) => c.ExpectedDispatch != (i < PermittedInputs) || c.Subject != start.Run.Subject
                    || c.ExpectedAddress != (i < PermittedInputs || i >= FirstParented)).Any()) throw Denied();
            var inputs = owner.Select(c => new SubmitCommandRequest(c.MessageId, start.Run.Tenant, c.Domain,
                c.AggregateId, c.Command.GetType().Name, JsonSerializer.SerializeToElement(c.Command, c.Command.GetType()))).ToArray();
            var rows = new List<(string Id, int Status)>();
            await WaitForLoginAsync(cancellation);
            async Task Checkpoint()
            {
                using var bound = CancellationTokenSource.CreateLinkedTokenSource(cancellation);
                bound.CancelAfter(TimeSpan.FromSeconds(30));
                if (!await observer.Checkpoint(start.Run.RunId, number, rows.Count, bound.Token).WaitAsync(bound.Token))
                    throw Denied();
            }

            await Checkpoint();
            async Task Submit(int index, string id, string domain, string aggregate)
            {
                var command = inputs[index];
                if (command.Domain != domain || command.AggregateId != aggregate) throw Denied();
                string execution = await server.SubmitAsync(command, cancellation);
                if (execution != command.MessageId) throw Denied();
                rows.Add((id, 202));
                await Checkpoint();
                // The selected restricted route confirms a synchronous terminal result.
                // A missing, nonterminal or failed result cannot authorize another write.
                if (await server.StatusAsync(execution, cancellation) != "Completed") throw Denied();
                rows.Add((id + "-poll", 200));
                await Checkpoint();
            }

            async Task Page(string id, string domain, string target, int count = 0)
            {
                long cursor = 0;
                for (int i = 0; i < Math.Max(count, 1); i++)
                {
                    var page = count == 0 ? await server.ReadAsync(domain, target, cursor, cancellation)
                        : await server.ReadSingleAsync(target, cursor, cancellation);
                    long next = StreamReadPageValidator.ValidateAndGetNextSequence(
                        new(start.Run.Tenant, domain, target, cursor, PageSize: count == 0 ? 100 : 1), page);
                    if (next <= cursor || page.Events.Where((e, j) => e.SequenceNumber != cursor + j + 1).Any()
                        || page.Metadata.IsTruncated != (i + 1 < count)
                        || count > 0 && page.Metadata.LatestSequence != count
                        || !page.Metadata.IsTruncated && next != page.Metadata.LatestSequence) throw Denied();
                    cursor = next;
                    rows.Add((id + "-" + (i + 1), 200));
                    await Checkpoint();
                }
            }

            await Submit(0, "task", "work", start.TaskId);
            await Page("calibration", "work", start.TaskId, 1);
            await server.RenewAsync(cancellation);
            await Submit(1, "assign", "work", start.TaskId);
            await Submit(2, "claim", "work", start.TaskId);
            await Page("task-page", "work", start.TaskId, 3);
            await Submit(3, "parent", "work", start.ParentId);
            await Page("parent-page", "work", start.ParentId, 1);
            await Submit(4, "request-child", "work-tree", "registry");
            // The public receipt does not establish completion of the asynchronous
            // child creation. Drain the selected scope before measuring stable heads.
            using (var limit = CancellationTokenSource.CreateLinkedTokenSource(cancellation))
            {
                limit.CancelAfter(TimeSpan.FromSeconds(30));
                if (!await observer.WaitForChild(start.Run.RunId, number, limit.Token).WaitAsync(limit.Token))
                    throw Denied();
            }
            await Page("tree-page", "work-tree", "registry");
            await Page("child-page", "work", start.ChildId);

            for (int i = PermittedInputs; i < inputs.Length; ++i)
            {
                var kind = i < FirstParented ? Control.Excluded : Control.Parented;
                rows.Add((i < FirstParented ? Commands[i] : i == FirstParented ? "parented" : "parented-proof",
                    await server.DenyAsync(kind, inputs[i], cancellation)));
                await Checkpoint();
            }
            foreach (var kind in new[] { Control.OtherDomain, Control.OtherOperation, Control.OtherStream,
                         Control.UnrelatedPoll, Control.OtherTenant, Control.ForgedHeader })
            {
                rows.Add((kind.ToString(), await server.DenyAsync(kind, inputs[0], cancellation)));
                await Checkpoint();
            }
            foreach (var kind in Enum.GetValues<IdentityControl>())
            {
                using var bound = CancellationTokenSource.CreateLinkedTokenSource(cancellation);
                bound.CancelAfter(TimeSpan.FromSeconds(30));
                var observation = await exerciseIdentity(kind, bound.Token).WaitAsync(bound.Token);
                if (!observation.Confirmed || observation.Control != kind || observation.Status != 401) throw Denied();
                rows.Add((kind.ToString(), observation.Status));
                await Checkpoint();
            }
            cancellation.ThrowIfCancellationRequested();
            using var read = CancellationTokenSource.CreateLinkedTokenSource(cancellation);
            read.CancelAfter(TimeSpan.FromSeconds(30));
            var effects = await observer.ReadStart(number, read.Token).WaitAsync(read.Token) ?? throw Denied();
            if (effects.Count != Cases.Count || rows.Count != Cases.Count) throw Denied();
            for (int i = 0; i < rows.Count; i++)
            {
                var row = effects[i];
                if (row.Run != start.Run.RunId || row.Start != number || row.Case != i + 1
                    || row.Decision != Cases[i] || row.HeadsEqual.Count != 4) throw Denied();
                if (row.Decision == Decision.Submit)
                {
                    int target = i switch { 0 or 3 or 5 => 0, 10 => 1, 13 => 3, _ => throw Denied() };
                    if (row.Dispatches != 1 || row.Appends != 1 || row.HeadsEqual[target]
                        || row.HeadsEqual.Count(equal => !equal) != 1) throw Denied();
                }
                else if (row.Appends != 0 || row.Dispatches != 0 || row.HeadsEqual.Contains(false)) throw Denied();
                if (row.Decision == Decision.Deny && (row.PayloadReads != 0 || row.StatusReads != 0
                    || row.StreamMetadataReads != 0 || row.StreamReads != 0)) throw Denied();
            }
            if (number == 1)
            {
                _first = start;
                _firstEffects = JsonSerializer.SerializeToUtf8Bytes(effects);
                Volatile.Write(ref _next, -1);
            }
            else if (await observer.ReadPair(read.Token).WaitAsync(read.Token) is not { } pair
                || pair.Count != Cases.Count * 2
                || !JsonSerializer.SerializeToUtf8Bytes(pair.Take(Cases.Count)).SequenceEqual(_firstEffects!)
                || !JsonSerializer.SerializeToUtf8Bytes(pair.Skip(Cases.Count)).SequenceEqual(
                    JsonSerializer.SerializeToUtf8Bytes(effects))) throw Denied();
            return rows.Select((row, i) => new CallerRow(row.Id, row.Status, effects[i])).ToArray();
        }
        catch (Exception error)
        {
            await host.Server.RetireCallerAsync();
            if (error is WorksRegistryServer.OwnershipUnavailable) throw;
            cancellation.ThrowIfCancellationRequested();
            throw Denied();
        }
    }
}
