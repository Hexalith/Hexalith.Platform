namespace Hexalith.Platform.Composition.Tests;

using Aspire.Hosting;
using Hexalith.Builds.Tooling.Runtime;
using Hexalith.Builds.Tooling.Workspace;
using Shouldly;

/// <summary>Checks that Projects package launch requires its exact prepared owner plan.</summary>
public sealed class PlatformProjectsPreparedEntryTests
{
    [Theory]
    [InlineData("missing")]
    [InlineData("mismatched")]
    public void RefusesMissingOrMismatchedOwnerBeforeAddingResources(string evidence)
    {
        using PlatformPartiesProofFixture fixture = new();
        var builder = DistributedApplication.CreateBuilder(new DistributedApplicationOptions { Args = ["--environment", "Development"], DisableDashboard = true, AllowUnsecuredTransport = true });
        var test = new ModuleTestSelection("projects", "durable-story-7-1-package", "mtp",
            "tests/Hexalith.Projects.Platform.IntegrationTests/Hexalith.Projects.Platform.IntegrationTests.csproj",
            "manifest-hash", "entry-hash", 300, 90, default, default, default, "package");
        var plan = fixture.Options.RunPlan! with
        {
            PlatformActiveModule = "projects",
            SourceMapping = fixture.Options.Mapping with { Mode = WorkspaceMode.Package, ActiveModule = "Hexalith.Projects" },
            SelectedTest = test,
            SelectedTests = [test],
            QualificationOwners = null,
            QualificationOwnersBinding = null,
        };
        PlatformPreparedNativeBuild.SelectsProjects(plan).ShouldBeTrue();
        if (evidence == "missing")
        {
            Should.Throw<InvalidDataException>(() => PlatformAppModel.ComposeRun(builder, plan, fixture.Key, fixture.Options.EventStoreSeedProject))
                .Message.ShouldContain("prepared Platform package run");
        }
        else
        {
            plan = plan with
            {
                PreparedNativeBuild = new(new string('a', 64), new Dictionary<string, NativeBuildComponent>(), new Dictionary<string, string>()),
                PreparedNativeBuildBinding = new string('b', 64),
            };
            Should.Throw<InvalidDataException>(() => PlatformAppModel.ComposePreparedRun(builder, plan, fixture.Key, fixture.Options.EventStoreSeedProject))
                .Message.ShouldContain("verified owner handoff");
        }
        builder.Resources.ShouldBeEmpty();
    }
}
