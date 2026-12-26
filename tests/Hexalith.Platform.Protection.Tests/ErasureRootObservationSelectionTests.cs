using System.Text.Json;
using System.Text.Json.Nodes;
using Hexalith.EventStore.Contracts.Security;
using Hexalith.EventStore.Server.Security;
using Shouldly;

namespace Hexalith.Platform.Protection.Tests;

/// <summary>Exercise actual retained guard indexes with the projection checks from the embedded owner plan.</summary>
public sealed class ErasureRootObservationSelectionTests
{
    [Theory]
    [InlineData("P05", false)]
    [InlineData("P29", false)]
    [InlineData("P20", true)]
    [InlineData("P21", true)]
    [InlineData("P22", true)]
    [InlineData("P39", true)]
    [InlineData(null, true)]
    public async Task OnlyGuardProjectionsAndGenericRecipesLoadDirectGuardOriginals(string? caseId, bool requiresGuard)
    {
        var token = TestContext.Current.CancellationToken;
        using var fixture = new ErasureRootEngineFixture();
        var custody = fixture.Custody;
        var current = (await custody.ReadAsync("tenant-a", token))!.Value;
        var transition = new GovernanceGuardTransition("tenant-a", "hold", GovernanceGuardOperation.RegisterHold,
            1, "epoch", "deletion", null, null, null, null, null, null, "", "");
        GuardedStateMutation[] mutations = [];
        string digest = ErasureRootCustody.Hash(mutations);
        string intent = ErasureRootCustody.Hash(new { Transition = transition, TargetMutationDigest = digest });
        current.Head.GuardAdmissions.Add(intent, new(transition, mutations, 1));
        current.Head.GuardAttempts.Add(intent, new(transition, digest, 1, 1, new("hold", intent, "Stale", 1, 0, "", "refusal")));
        (await custody.SaveAsync("tenant-a", current.Version, current.Head, token)).ShouldBeTrue();

        var head = (await custody.ReadAsync("tenant-a", token, false))!.Value.Head;
        head.GuardAttempts.ShouldBeEmpty();
        head.GuardAdmissions.ShouldBeEmpty();
        var payload = new JsonObject { ["transition"] = JsonSerializer.SerializeToNode(transition), ["targets"] = JsonSerializer.SerializeToNode(mutations) };
        var call = new ProtectionQualificationNativeCall("call", ProtectionQualificationNativeCallKind.Guard, payload);
        var request = new JsonObject { ["caseId"] = caseId, ["operationId"] = "op" };
        var operation = new ProtectionQualificationOperation("executor", "binding", "attempt", ProtectionQualificationOperationJournal.Digest(request), request);
        operation.Calls.Add(call.Id, new(call));
        head.QualificationOperations.Add(ProtectionQualificationOperationJournal.Id("executor", "op"), operation);
        int reads = fixture.Store.ArchiveReads;

        await ErasureRootObservationSelection.SelectAsync(custody, head, new HashSet<string> { "op" }, caseId, [], token);

        head.QualificationOperations.Values.Single().Calls[call.Id].Call.ShouldBe(call);
        if (requiresGuard)
        {
            head.GuardAttempts[intent].Receipt.ReceiptId.ShouldBe("refusal");
            head.GuardAdmissions[intent].Transition.OperationId.ShouldBe("hold");
        }
        else
        {
            fixture.Store.ArchiveReads.ShouldBe(reads);
            head.GuardAttempts.ShouldBeEmpty();
            head.GuardAdmissions.ShouldBeEmpty();
        }
    }
}
