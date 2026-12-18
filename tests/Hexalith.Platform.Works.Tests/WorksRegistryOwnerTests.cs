namespace Hexalith.Platform.Works.Tests;

using System.Text.Json;

using Hexalith.EventStore.Contracts.Effects;
using Hexalith.EventStore.Contracts.Projections;
using Hexalith.EventStore.Contracts.Serialization;
using Hexalith.EventStore.Server.Commands;
using Hexalith.Works.Contracts.Commands;
using Hexalith.Works.Contracts.Events;
using Hexalith.Works.Contracts.State;
using Hexalith.Works.Contracts.ValueObjects;
using Hexalith.Works.Server.Aggregates;

using Microsoft.AspNetCore.Builder;
using Microsoft.Extensions.DependencyInjection;

using Shouldly;

/// <summary>Component checks against isolated Works binaries and their exact serialized examples.</summary>
public sealed class WorksRegistryOwnerTests
{
    [Fact]
    public void OnlyTheRequestedParentInTheOriginalTenantCanAdmit()
    {
        ChildRequested source = Read<ChildRequested>();
        var command = new AdmitChild(source.RequestId, source.Request);
        WorkItemState intended = Parent(source.Request.TenantId, source.Request.Parent);
        WorkItemState other = Parent(source.Request.TenantId, new WorkItemId("work-other"));
        WorkItemState foreign = Parent(new TenantId("tenant-other"), source.Request.Parent);

        foreach (WorkItemState wrong in new[] { other, foreign })
        {
            long before = wrong.Sequence;
            Should.Throw<InvalidOperationException>(() => WorkItemAggregate.Admit(command, wrong));
            wrong.Sequence.ShouldBe(before);
            wrong.Admissions.ShouldBeEmpty();
        }

        ChildAdmitted admitted = WorkItemAggregate.Admit(command, intended).Events.Single().ShouldBeOfType<ChildAdmitted>();
        admitted.Admission.ShouldBe(Read<ChildAdmitted>().Admission);
        intended.Apply(admitted);
        intended.Sequence.ShouldBe(5);
        WorkItemAggregate.Admit(command, intended).Events.ShouldBeEmpty();
        intended.Admissions.Count.ShouldBe(1);
    }

    [Fact]
    public async Task ActorRegistrationReadsOwnerBytesAndRequiresCurrentCreating()
    {
        string directory = Directory.CreateTempSubdirectory("registry-owner-").FullName;
        try
        {
            var builder = WebApplication.CreateBuilder(new WebApplicationOptions { EnvironmentName = "Development" });
            string revision = Environment.GetEnvironmentVariable("WorksRegistryOwnerRevision").ShouldNotBeNull();
            if (Environment.GetEnvironmentVariable("WORKS_REGISTRY_BINDINGS_OUTPUT") is { } output)
                Hexalith.Platform.Composition.PlatformEventStoreExtensionBindings.WriteWorksRegistry(output,
                    Environment.GetEnvironmentVariable("HEXALITH_PLATFORM_ROOT").ShouldNotBeNull(),
                    Environment.GetEnvironmentVariable("WorksRegistryOwnerRoot").ShouldNotBeNull(), revision);
            builder.Configuration["Platform:Works:RegistryAuditDirectory"] = directory;
            builder.Configuration["Platform:Works:RegistryOwnerRevision"] = revision;
            Should.Throw<InvalidOperationException>(() => WorksRegistryActorServices.Register(builder, true));
            builder.Configuration["EventStore:RouteCatalog:DevelopmentBootstrap:CatalogPath"] = Path.Combine(directory, "catalog");
            WorksRegistryActorServices.Register(builder, true);
            await using ServiceProvider services = builder.Services.BuildServiceProvider();
            var reader = services.GetServices<IRegistryChildCreationEvidenceAdapter>().Single()
                .ShouldBeOfType<RegistryChildCreationEvidenceAdapter>();
            builder.Services.Single(d => d.ServiceType == typeof(ITrustedEffectSourceFloorProvider))
                .ImplementationType.ShouldBe(typeof(ActorTrustedEffectSourceFloorProvider));
            builder.Services.Single(d => d.ServiceType == typeof(ITrustedEffectJointRetentionPolicy))
                .ImplementationType.ShouldBe(typeof(ActorTrustedEffectJointRetentionPolicy));
            var audit = new TrustedEffectAuditRecord("submission", "tenant-alpha", null, "works", "works.registry-admit", "attempted");
            await services.GetServices<ITrustedEffectAuditSink>().Single().AppendAsync(audit, TestContext.Current.CancellationToken);
            JsonSerializer.Deserialize<TrustedEffectAuditRecord>(File.ReadAllLines(Path.Combine(directory, "trusted-effects.jsonl")).Single())
                .ShouldBe(audit);

            ProjectionEventDto[] facts = [.. new[] { "ChildRequested", "EdgeReserved", "ChildCreateAuthorized", "EdgeAttached" }
                .Select((name, index) => new ProjectionEventDto(name, Bytes(name), "json", index + 1, DateTimeOffset.UnixEpoch, "correlation"))];
            byte[] payload = Bytes("CreateWorkItem", "WorkTreeGolden");
            var creation = reader.ReadCommand(payload).ShouldNotBeNull();
            creation.ShouldBe(new RegistryChildCreation("tenant-alpha", "work-001", "child-001", "reservation-1", 1,
                Read<ChildAdmitted>().Admission.Digest));
            reader.ReadAuthorization(facts[2]).ShouldBe(creation);
            reader.FoldCreating(facts[..2], creation.Child).ShouldBeNull();
            reader.FoldCreating(facts[..3], creation.Child).ShouldBe((creation, 3L));
            reader.FoldCreating(facts, creation.Child).ShouldBeNull();
            Should.Throw<InvalidOperationException>(() => reader.FoldCreating([facts[0], facts[2]], creation.Child));
            var command = JsonSerializer.Deserialize<CreateWorkItem>(payload, EventStorePayloadSerialization.Options)!;
            var created = WorkItemAggregate.CreateAuthorized(command, null).Events.Single().ShouldBeOfType<WorkItemCreated>();
            JsonSerializer.SerializeToUtf8Bytes(created)
                .ShouldBe(Bytes("WorkItemCreated", "WorkTreeGolden"));
        }
        finally { Directory.Delete(directory, recursive: true); }
    }

    internal static WorkItemState Parent(TenantId tenant, WorkItemId parent)
    {
        var state = new WorkItemState();
        state.Apply(Read<WorkItemCreated>() with { TenantId = tenant, WorkItemId = parent, AggregateId = parent.Value });
        state.Apply(Read<WorkItemAssigned>() with { TenantId = tenant, WorkItemId = parent, AggregateId = parent.Value });
        state.Apply(Read<WorkItemQueued>() with { TenantId = tenant, WorkItemId = parent, AggregateId = parent.Value });
        state.Apply(Read<WorkItemClaimed>() with { TenantId = tenant, WorkItemId = parent, AggregateId = parent.Value });
        return state;
    }

    internal static T Read<T>() => JsonSerializer.Deserialize<T>(Bytes(typeof(T).Name), EventStorePayloadSerialization.Options)!;

    internal static byte[] Bytes(string name, string folder = "EventPersisterGolden")
        => File.ReadAllBytes(Path.Combine(AppContext.BaseDirectory, folder, name + ".v1.json"));
}
