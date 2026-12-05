namespace Hexalith.Platform.Composition.Tests;

using Hexalith.Builds.Tooling.Runtime;
using Hexalith.Builds.Tooling.Workspace;
using Shouldly;

public sealed class PlatformProjectsNativeRealmTests
{
    [Fact]
    public void OnlyTheExactDevelopmentSourceSelectionUsesTheRealm()
    {
        const string ProjectsEntry = "tests/Hexalith.Projects.Platform.IntegrationTests/Hexalith.Projects.Platform.IntegrationTests.csproj";
        DateTimeOffset requestedAt = DateTimeOffset.UnixEpoch;
        ModuleTestSelection selected = new("projects", "durable-story-7-1", "mtp", ProjectsEntry, "", "", 300, 90,
            requestedAt, requestedAt.AddMinutes(5), requestedAt.AddMinutes(5), "source");
        string root = Path.GetTempPath();
        SourceMapping mapping = new(WorkspaceMode.Source, root, "Hexalith.Projects", [], false);
        CompositionRunPlan plan = CompositionRunPlanFactory.Create(CompositionRunPlanFactory.NewRunId(), root, root,
            CompositionPortAllocator.Allocate(1), [], [], mapping,
            platformDeclarationPaths: [Path.Combine(root, "hexalith.module-manifest.v2.json")], platformActiveModule: "projects") with
        {
            SelectedTest = selected,
            SelectedTests = [selected],
        };

        PlatformAppModel.SelectsProjectsNativeRealm(plan, developmentRun: true).ShouldBeTrue();
        PlatformAppModel.SelectsProjectsNativeRealm(plan, developmentRun: false).ShouldBeFalse();
        foreach (CompositionRunPlan other in new[]
        {
            plan with { SourceMapping = null },
            plan with { SourceMapping = mapping with { Mode = WorkspaceMode.Package } },
            plan with { PlatformActiveModule = "conversations" },
            plan with { SelectedTest = null },
            plan with { SelectedTests = [] },
            plan with { SelectedTests = [selected, selected with { Name = "other" }] },
            plan with { SelectedTests = [selected with { EntryHash = "mismatched" }] },
        })
            PlatformAppModel.SelectsProjectsNativeRealm(other, developmentRun: true).ShouldBeFalse();

        foreach (ModuleTestSelection other in new[]
        {
            selected with { ModuleId = "conversations" },
            selected with { Name = "other" },
            selected with { Executor = "dotnet" },
            selected with { Mode = "package" },
            selected with { Entry = "another.csproj" },
        })
            PlatformAppModel.SelectsProjectsNativeRealm(plan with { SelectedTest = other, SelectedTests = [other] }, developmentRun: true).ShouldBeFalse();
    }
}
