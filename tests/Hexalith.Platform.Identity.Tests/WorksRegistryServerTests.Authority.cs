namespace Hexalith.Platform.Identity.Tests;

using System.Net;
using System.Security.Cryptography;
using Microsoft.AspNetCore.WebUtilities;
using Microsoft.IdentityModel.JsonWebTokens;
using Shouldly;

public sealed partial class WorksRegistryServerTests
{
    private string _sessionId = "direct-session";
    private int _introspections;
    private WorksRegistryStart SelectedStart() => new(
        new WorksRegistryRun(Guid.NewGuid(), Guid.NewGuid(), Guid.NewGuid(), Guid.NewGuid(),
            DateTimeOffset.UtcNow.AddMinutes(-1), DateTimeOffset.UtcNow.AddMinutes(30),
            TimeSpan.FromMinutes(3), "human", Tenant, Issuer, Redirect, "https://gateway.invalid/"),
        1, Guid.NewGuid(), Guid.NewGuid(), Convert.ToBase64String(_key.ExportSubjectPublicKeyInfo()),
        "root", "parent", "child");

    private WorksRegistryObservation Observe(WorksRegistryStart selected) => new(selected,
        true, true, true, true, true, true, "works-registry-ui", ["ui"], ["hexalith-eventstore"],
        [Tenant], ["work", "work-tree"], ["CreateWorkItem", "AssignWorkItem", "ClaimWorkItem", "RequestChild", "StreamRead"],
        _sessionId);

    private WorksRegistryRunAuthority Confidential(WorksRegistryStart selected) =>
        WorksRegistryRunAuthority.ForServer(selected, (id, realm, session, ct) =>
        {
            ct.ThrowIfCancellationRequested();
            return Task.FromResult(_current && id == selected.EnrollmentId && realm == selected.RealmInstance
                && (session is null || session == _sessionId) ? Observe(selected) : null);
        });

    private async Task<HttpResponseMessage> WithIntrospectionAsync(HttpRequestMessage request,
        Action<Dictionary<string, object>>? change = null)
    {
        if (request.RequestUri!.AbsoluteUri != Issuer + "/protocol/openid-connect/token/introspect")
            return await RespondAsync(request);
        _introspections++;
        var fields = QueryHelpers.ParseQuery(await request.Content!.ReadAsStringAsync(Token));
        if (request.Method != HttpMethod.Post || fields.Count != 4 || fields["token_type_hint"] != "access_token"
            || fields["client_secret"] != _expectedSecret || fields["client_id"] != "works-registry-ui")
            throw new InvalidOperationException();
        var jwt = new JsonWebToken(fields["token"].ToString());
        var data = new Dictionary<string, object>
        {
            ["active"] = jwt.Id != _revoked, ["iss"] = jwt.Issuer, ["sub"] = jwt.Subject,
            ["client_id"] = "works-registry-ui", ["jti"] = jwt.Id, ["sid"] = jwt.GetPayloadValue<string>("sid"),
            ["exp"] = jwt.GetPayloadValue<long>("exp"),
        };
        change?.Invoke(data);
        return Reply(data);
    }

    [Fact]
    public async Task GatewaySeesOnlyPublishedSessionAndRechecksOnEveryUse()
    {
        if (!OperatingSystem.IsLinux()) return;
        var start = SelectedStart();
        var confidential = Confidential(start);
        var gateway = WorksRegistryRunAuthority.ForGateway(start, confidential.ReadForGatewayAsync);
        Task<bool> Current(string? id) => gateway.IsCurrentAsync(start.EnrollmentId, start.RealmInstance, id, Token);
        int hidden = 0;
        async Task<HttpResponseMessage> Send(HttpRequestMessage request)
        {
            if (request.RequestUri!.AbsolutePath.EndsWith("/introspect", StringComparison.Ordinal) && _introspections < 2)
            {
                (await Current(_lastId.ShouldNotBeNull())).ShouldBeFalse();
                hidden++;
            }
            return await WithIntrospectionAsync(request);
        }
        await using var server = Open(Send, approval: WorksRegistryEnrollment.FromAuthority(confidential));
        (await Current(null)).ShouldBeTrue();
        await LoginAsync(server);
        hidden.ShouldBe(2);
        var first = _lastId.ShouldNotBeNull();
        (await Current(first)).ShouldBeTrue();
        (await Current("unknown")).ShouldBeFalse();
        _introspections.ShouldBe(3);
        await server.RenewAsync(Token);
        var second = _lastId.ShouldNotBeNull();
        second.ShouldNotBe(first);
        (await Current(first)).ShouldBeFalse();
        (await Current(second)).ShouldBeTrue();
        _revoked = second;
        (await Current(second)).ShouldBeFalse();
        await RefusesAsync(() => server.StatusAsync("accepted", Token));
        _calls.ShouldBe(0);
        _revoked = null;
        (await Current(second)).ShouldBeFalse();
        (await Current(null)).ShouldBeFalse();
    }

    [Theory]
    [InlineData("active")]
    [InlineData("sid")]
    [InlineData("jti")]
    [InlineData("client_id")]
    [InlineData("iss")]
    [InlineData("sub")]
    [InlineData("exp")]
    [InlineData("act")]
    [InlineData("unavailable")]
    [InlineData("missing")]
    [InlineData("during-publication")]
    public async Task FailedIntrospectionCannotLeavePublishedAuthority(string reason)
    {
        if (!OperatingSystem.IsLinux()) return;
        var start = SelectedStart();
        var confidential = Confidential(start);
        await using var server = Open(request => WithIntrospectionAsync(request, fields =>
        {
            switch (reason)
            {
                case "unavailable": throw new HttpRequestException("sensitive");
                case "missing": fields.Remove("sid"); break;
                case "active": fields["active"] = false; break;
                case "during-publication": fields["active"] = _introspections == 1; break;
                case "exp": fields["exp"] = 1L; break;
                default: fields[reason] = "unexpected"; break;
            }
        }), approval: WorksRegistryEnrollment.FromAuthority(confidential));
        await RefusesAsync(() => LoginAsync(server));
        _introspections.ShouldBe(reason == "during-publication" ? 2 : 1);
        File.Exists(PathName).ShouldBeFalse();
        Directory.GetFiles(_root).ShouldBeEmpty();
        (await confidential.IsCurrentAsync(start.EnrollmentId, start.RealmInstance, _lastId, Token)).ShouldBeFalse();
    }

    [Theory]
    [InlineData("release")]
    [InlineData("reused")]
    [InlineData("start")]
    [InlineData("key")]
    [InlineData("window")]
    [InlineData("future")]
    [InlineData("lifetime")]
    [InlineData("redirect")]
    [InlineData("gateway")]
    [InlineData("streams")]
    public void MissingOrInconsistentRunBindingsRefuseBeforeUse(string failure)
    {
        var start = SelectedStart();
        var run = start.Run;
        var invalid = failure switch
        {
            "release" => start with { Run = run with { ExecutionRelease = Guid.Empty } },
            "reused" => start with { Run = run with { OperatorDecision = run.IdentityDecision } },
            "start" => start with { Number = 0 },
            "key" => start with { SigningKey = "invalid" },
            "window" => start with { Run = run with { ExpiresAt = run.ValidFrom.AddMinutes(61) } },
            "future" => start with { Run = run with { ValidFrom = DateTimeOffset.UtcNow.AddMinutes(1) } },
            "lifetime" => start with { Run = run with { MaximumAccessLifetime = TimeSpan.FromSeconds(301) } },
            "redirect" => start with { Run = run with { RedirectUri = "http://other.invalid/callback" } },
            "gateway" => start with { Run = run with { GatewayOrigin = "http://other.invalid/" } },
            _ => start with { ParentId = start.TaskId },
        };
        Should.Throw<InvalidOperationException>(() => Confidential(invalid)).Message.ShouldBe("Registry access unavailable.");
    }

    [Fact]
    public async Task ChangedOrUnavailableProtectedSnapshotNeverFallsBackToAnEarlierDecision()
    {
        var start = SelectedStart();
        WorksRegistryStart? current = start;
        var server = WorksRegistryRunAuthority.ForServer(start, (_, _, _, _) => current is null
            ? throw new InvalidOperationException("sensitive") : Task.FromResult<WorksRegistryObservation?>(Observe(current)));
        var gateway = WorksRegistryRunAuthority.ForGateway(start, server.ReadForGatewayAsync);
        var other = WorksRegistryRunAuthority.ForGateway(start with { ParentId = "other" }, server.ReadForGatewayAsync);
        (await gateway.IsCurrentAsync(start.EnrollmentId, start.RealmInstance, null, Token)).ShouldBeTrue();
        (await other.IsCurrentAsync(start.EnrollmentId, start.RealmInstance, null, Token)).ShouldBeFalse();
        current = start with { Run = start.Run with { ExecutionRelease = Guid.NewGuid() } };
        (await gateway.IsCurrentAsync(start.EnrollmentId, start.RealmInstance, null, Token)).ShouldBeFalse();
        current = null;
        (await gateway.IsCurrentAsync(start.EnrollmentId, start.RealmInstance, null, Token)).ShouldBeFalse();
    }

    [Theory]
    [InlineData("identity")]
    [InlineData("operator")]
    [InlineData("release")]
    [InlineData("realm")]
    [InlineData("ordinary")]
    [InlineData("revocation")]
    [InlineData("client")]
    [InlineData("surface")]
    [InlineData("audience")]
    [InlineData("tenant")]
    [InlineData("domain")]
    [InlineData("permission")]
    [InlineData("session")]
    public async Task ChangedObservationStopsBeforeContactingIssuer(string change)
    {
        if (!OperatingSystem.IsLinux()) return;
        var start = SelectedStart();
        var state = Observe(start);
        var server = WorksRegistryRunAuthority.ForServer(start,
            (_, _, _, _) => Task.FromResult<WorksRegistryObservation?>(state));
        await using var host = Open(request => WithIntrospectionAsync(request),
            approval: WorksRegistryEnrollment.FromAuthority(server));
        await LoginAsync(host);
        int checks = _introspections;
        state = change switch
        {
            "identity" => state with { IdentityApproved = false },
            "operator" => state with { OperatorApproved = false },
            "release" => state with { ExecutionReleased = false },
            "realm" => state with { RealmReady = false },
            "ordinary" => state with { OrdinarySubject = false },
            "revocation" => state with { EnrollmentActive = false },
            "client" => state with { ClientId = "other" },
            "surface" => state with { Surfaces = ["ui", "ui"] },
            "audience" => state with { Audiences = ["other"] },
            "tenant" => state with { Tenants = [Tenant, "other"] },
            "domain" => state with { Domains = ["work", "work"] },
            "permission" => state with { Permissions = [.. state.Permissions, "AdmitChild"] },
            _ => state with { ActiveDirectSession = "other" },
        };
        await RefusesAsync(() => host.RenewAsync(Token));
        _introspections.ShouldBe(checks);
        _calls.ShouldBe(0);
    }

    [Fact]
    public async Task NearExpiryRotatesBeforeTheNextRequestWithoutReplayingIt()
    {
        if (!OperatingSystem.IsLinux()) return;
        var start = SelectedStart();
        int exchanges = 0;
        async Task<HttpResponseMessage> Send(HttpRequestMessage request)
        {
            if (request.RequestUri!.AbsoluteUri == Issuer + "/protocol/openid-connect/token" && ++exchanges == 1)
            {
                var access = Signed(c => c["sid"] = _sessionId, expires: DateTime.UtcNow.AddSeconds(25));
                _rotation = "inert";
                return Reply(new { access_token = access, refresh_token = _rotation, token_type = "Bearer" });
            }
            return await WithIntrospectionAsync(request);
        }
        await using var server = Open(Send, approval: WorksRegistryEnrollment.FromAuthority(Confidential(start)));
        await LoginAsync(server);
        (await server.StatusAsync("accepted", Token)).ShouldBe("Completed");
        exchanges.ShouldBe(2);
        _calls.ShouldBe(1);
    }

    [Fact]
    public async Task RefreshCannotSwitchToAnotherDirectSession()
    {
        if (!OperatingSystem.IsLinux()) return;
        var start = SelectedStart();
        var authority = Confidential(start);
        var original = _sessionId;
        async Task<HttpResponseMessage> Send(HttpRequestMessage request)
        {
            if (request.RequestUri!.AbsoluteUri == Issuer + "/protocol/openid-connect/token" && _rotation is not null)
                _sessionId = "different";
            return await WithIntrospectionAsync(request);
        }
        await using var server = Open(Send, approval: WorksRegistryEnrollment.FromAuthority(authority));
        await LoginAsync(server);
        var old = _lastId;
        await RefusesAsync(() => server.RenewAsync(Token));
        _sessionId.ShouldNotBe(original);
        (await authority.IsCurrentAsync(start.EnrollmentId, start.RealmInstance, old, Token)).ShouldBeFalse();
        (await authority.IsCurrentAsync(start.EnrollmentId, start.RealmInstance, _lastId, Token)).ShouldBeFalse();
        _calls.ShouldBe(0);
    }

    [Fact]
    public async Task StaleGatewayCheckCannotSucceedAfterRotation()
    {
        if (!OperatingSystem.IsLinux()) return;
        var start = SelectedStart();
        var server = Confidential(start);
        var entered = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        var resume = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        async Task<HttpResponseMessage> Send(HttpRequestMessage request)
        {
            var response = await WithIntrospectionAsync(request);
            if (_introspections == 3)
            {
                entered.TrySetResult();
                await resume.Task.WaitAsync(Token);
            }
            return response;
        }
        await using var host = Open(Send, approval: WorksRegistryEnrollment.FromAuthority(server));
        await LoginAsync(host);
        var pending = server.IsCurrentAsync(start.EnrollmentId, start.RealmInstance, _lastId, Token);
        await entered.Task.WaitAsync(TimeSpan.FromSeconds(3), Token);
        try { await host.RenewAsync(Token); }
        finally { resume.TrySetResult(); }
        (await pending).ShouldBeFalse();
    }

    [Theory]
    [InlineData("success")]
    [InlineData("key")]
    [InlineData("scope")]
    [InlineData("enrollment")]
    [InlineData("stream")]
    [InlineData("fallback")]
    public async Task TransitionPinsTheRunAndRequiresFreshStartBindings(string test)
    {
        if (!OperatingSystem.IsLinux()) return;
        var start = SelectedStart();
        var first = Confidential(start);
        await using var server = Open(request => WithIntrospectionAsync(request), approval: WorksRegistryEnrollment.FromAuthority(first));
        await LoginAsync(server);
        string previous = _lastId.ShouldNotBeNull();
        _expectedSecret = "inert-two";
        _key.Dispose();
        _key = RSA.Create(2048);
        var next = start with
        {
            Number = 2, RealmInstance = Guid.NewGuid(), EnrollmentId = test == "enrollment" ? start.EnrollmentId : Guid.NewGuid(),
            SigningKey = test == "key" ? start.SigningKey : Convert.ToBase64String(_key.ExportSubjectPublicKeyInfo()),
            Run = test == "scope" ? start.Run with { OperatorDecision = Guid.NewGuid() } : start.Run,
            TaskId = "next", ParentId = "next-parent", ChildId = test == "stream" ? start.ParentId : "next-child",
        };
        var second = Confidential(next);
        Task Restart() => server.RestartAsync(test == "fallback" ? Authority() : second, _expectedSecret,
            (_, _, _) => Task.FromResult(true), Token);
        if (test == "success")
        {
            await Restart();
            _sessionId = "new-session";
            await LoginAsync(server);
            (await second.IsCurrentAsync(next.EnrollmentId, next.RealmInstance, _lastId, Token)).ShouldBeTrue();
        }
        else await RefusesAsync(Restart);
        (await first.IsCurrentAsync(start.EnrollmentId, start.RealmInstance, previous, Token)).ShouldBeFalse();
    }

    [Fact]
    public async Task OutstandingGatewayDecisionCannotCrossPausedRestart()
    {
        if (!OperatingSystem.IsLinux()) return;
        var start = SelectedStart();
        var first = Confidential(start);
        var inspecting = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        var resuming = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        var switching = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        var release = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);
        async Task<HttpResponseMessage> Send(HttpRequestMessage request)
        {
            var response = await WithIntrospectionAsync(request);
            if (_introspections == 3)
            {
                inspecting.TrySetResult();
                await resuming.Task.WaitAsync(Token);
            }
            return response;
        }
        await using var server = Open(Send, approval: WorksRegistryEnrollment.FromAuthority(first));
        await LoginAsync(server);
        string previous = _lastId.ShouldNotBeNull();
        var decision = first.ReadForGatewayAsync(start.EnrollmentId, start.RealmInstance, previous, Token);
        await inspecting.Task.WaitAsync(TimeSpan.FromSeconds(5), Token);
        using var key = RSA.Create(2048);
        var next = start with
        {
            Number = 2, EnrollmentId = Guid.NewGuid(), RealmInstance = Guid.NewGuid(),
            TaskId = "second", ParentId = "second-parent", ChildId = "second-child",
            SigningKey = Convert.ToBase64String(key.ExportSubjectPublicKeyInfo()),
        };
        var second = WorksRegistryRunAuthority.ForServer(next, async (_, _, _, cancellation) =>
        {
            switching.TrySetResult();
            await release.Task.WaitAsync(cancellation);
            return Observe(next);
        });
        var restart = server.RestartAsync(second, "inert-two", (_, _, _) => Task.FromResult(true), Token);
        try
        {
            await switching.Task.WaitAsync(TimeSpan.FromSeconds(5), Token);
            (await first.ReadForGatewayAsync(start.EnrollmentId, start.RealmInstance, previous, Token)).ShouldBeNull();
            (await server.ReadForGatewayAsync(next.EnrollmentId, next.RealmInstance, null, Token)).ShouldBeNull();
            resuming.TrySetResult();
            (await decision.WaitAsync(TimeSpan.FromSeconds(5), Token)).ShouldBeNull();
        }
        finally
        {
            resuming.TrySetResult();
            release.TrySetResult();
            await restart;
        }
        (await server.ReadForGatewayAsync(next.EnrollmentId, next.RealmInstance, null, Token)).ShouldBe(next);
    }

    [Fact]
    public async Task BusyCleanupRetriesOnlyObservationAndRespectsCancellation()
    {
        var resource = new WorksRegistryResource(Guid.NewGuid(), Guid.NewGuid(), Guid.NewGuid());
        var report = new WorksRegistryRemoval(resource, true, true, true, true, true, true, true, true, true);
        int commands = 0, reads = 0;
        var cleanup = new WorksRegistryCleanup(resource, (_, _, _) =>
        {
            commands++;
            throw new IOException();
        }, (_, _) => ++reads switch
        {
            1 or 3 => throw new IOException(),
            2 => Task.FromResult<WorksRegistryRemoval?>(report with { CredentialsRemoved = false }),
            _ => Task.FromResult<WorksRegistryRemoval?>(report),
        });
        (await cleanup.RemoveAndVerifyAsync(Token)).ShouldBeTrue();
        commands.ShouldBe(1);
        reads.ShouldBe(4);
        using var cancelled = new CancellationTokenSource();
        var interrupted = new WorksRegistryCleanup(resource, (_, _, _) => throw new InvalidOperationException(),
            (_, _) => { cancelled.Cancel(); throw new IOException(); });
        await Should.ThrowAsync<OperationCanceledException>(() => interrupted.RemoveAndVerifyAsync(cancelled.Token));
    }

    [Fact]
    public async Task CleanupRechecksLostRepliesAndEveryRemovalFlagForBothStarts()
    {
        Guid run = Guid.NewGuid();
        for (int start = 1; start <= 2; start++)
        {
            var resource = new WorksRegistryResource(run, Guid.NewGuid(), Guid.NewGuid());
            var complete = new WorksRegistryRemoval(resource, true, true, true, true, true, true, true, true, true);
            foreach (var missing in new[]
            {
                complete with { SessionsRevoked = false }, complete with { GrantsRemoved = false },
                complete with { ClientRemoved = false }, complete with { SubjectRemoved = false },
                complete with { RealmRemoved = false }, complete with { CredentialsRemoved = false },
                complete with { FilesRemoved = false }, complete with { ProcessesStopped = false },
                complete with { IsolatedResourcesRemoved = false },
            })
            {
                int observations = 0;
                var incomplete = new WorksRegistryCleanup(resource, (_, _, _) => throw new IOException(),
                    (_, _) => { observations++; return Task.FromResult<WorksRegistryRemoval?>(missing); });
                (await incomplete.RemoveAndVerifyAsync(Token)).ShouldBeFalse();
                observations.ShouldBe(2);
            }
            var result = complete with { SessionsRevoked = false, GrantsRemoved = false, RealmRemoved = false };
            var commands = new List<bool>();
            var cleanup = new WorksRegistryCleanup(resource, (target, full, _) =>
            {
                target.ShouldBe(resource);
                commands.Add(full);
                result = complete with { RealmRemoved = full };
                throw new IOException();
            }, (_, _) => Task.FromResult<WorksRegistryRemoval?>(result));
            (await cleanup.RevokeAndVerifyAsync(resource.EnrollmentId, resource.RealmInstance, Token)).ShouldBeTrue();
            (await Task.WhenAll(cleanup.RemoveAndVerifyAsync(Token), cleanup.RemoveAndVerifyAsync(Token)))
                .ShouldBe(new[] { true, true });
            commands.ShouldBe(new[] { false, true });
        }
    }

    [Fact]
    public async Task CleanupRequiresIndependentConfirmationAndSurvivesRealmRemoval()
    {
        var subject = new WorksRegistryResource(Guid.NewGuid(), Guid.NewGuid(), Guid.NewGuid());
        int requests = 0;
        WorksRegistryRemoval? result = null;
        var cleanup = new WorksRegistryCleanup(subject,
            (_, _, _) => { requests++; return Task.CompletedTask; }, (_, _) => Task.FromResult(result));
        Task<bool> VerifyRevokedAsync() => cleanup.RevokeAndVerifyAsync(subject.EnrollmentId, subject.RealmInstance, Token);
        (await cleanup.RevokeAndVerifyAsync(subject.EnrollmentId, Guid.NewGuid(), Token)).ShouldBeFalse();
        (await VerifyRevokedAsync()).ShouldBeFalse();
        requests.ShouldBe(0);
        result = new WorksRegistryRemoval(subject, false, false, false, false, false, false, false, false, false);
        (await VerifyRevokedAsync()).ShouldBeFalse();
        requests.ShouldBe(1);
        result = new WorksRegistryRemoval(subject, true, true, true, true, true, true, false, true, true);
        (await VerifyRevokedAsync()).ShouldBeTrue();
        requests.ShouldBe(1);
        (await cleanup.RemoveAndVerifyAsync(Token)).ShouldBeFalse();
        requests.ShouldBe(2);
        result = result with { FilesRemoved = true };
        (await cleanup.RemoveAndVerifyAsync(Token)).ShouldBeTrue();
        (await VerifyRevokedAsync()).ShouldBeTrue();
        requests.ShouldBe(2);
        result = result with { Resource = subject with { RunId = Guid.NewGuid() } };
        (await VerifyRevokedAsync()).ShouldBeFalse();
        requests.ShouldBe(2);
    }
}
