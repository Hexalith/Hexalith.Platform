namespace Hexalith.Platform.Identity.Tests;

using System.Diagnostics;
using System.Runtime.CompilerServices;
using System.Text.Json;
using Shouldly;

public sealed partial class WorksRegistryServerTests
{
    [Fact]
    public async Task PrivateOperatorSelectionMatchesIdentityContract()
    {
        if (!OperatingSystem.IsLinux()) return;

        // Only an inert record crosses this anonymous pipe. The operator CLI never exports a record.
        var start = new ProcessStartInfo("/usr/bin/python3")
        {
            WorkingDirectory = FixtureDirectory(),
            UseShellExecute = false,
            RedirectStandardOutput = true,
            RedirectStandardError = true,
            ArgumentList =
            {
                "-I", "-B", "-c",
                "import sys; sys.path.insert(0, '.'); import decision_fixtures; " +
                "sys.stdout.buffer.write(decision_fixtures.fixture_check())",
            },
        };
        using var process = Process.Start(start)!;
        var output = process.StandardOutput.ReadToEndAsync(Token);
        var errors = process.StandardError.ReadToEndAsync(Token);
        try
        {
            await process.WaitForExitAsync(Token).WaitAsync(TimeSpan.FromSeconds(30), Token);
        }
        finally
        {
            if (!process.HasExited)
            {
                process.Kill(entireProcessTree: true);
                await process.WaitForExitAsync(CancellationToken.None);
            }
        }

        process.ExitCode.ShouldBe(0);
        (await errors).Length.ShouldBe(0);
        var run = JsonSerializer.Deserialize<WorksRegistryRun>(await output, new JsonSerializerOptions
        {
            AllowDuplicateProperties = false,
            UnmappedMemberHandling = System.Text.Json.Serialization.JsonUnmappedMemberHandling.Disallow,
            RespectRequiredConstructorParameters = true,
        });
        var expected = new WorksRegistryRun(
            Guid.Parse("00000000-0000-0000-0000-000000000001"),
            Guid.Parse("00000000-0000-0000-0000-000000000002"),
            Guid.Parse("00000000-0000-0000-0000-000000000003"),
            Guid.Parse("00000000-0000-0000-0000-000000000004"),
            new DateTimeOffset(2031, 1, 2, 11, 57, 0, TimeSpan.Zero),
            new DateTimeOffset(2031, 1, 2, 12, 50, 0, TimeSpan.Zero),
            TimeSpan.FromSeconds(300), "00000000-0000-0000-0000-000000000005",
            "sdk415-tree-q131-01", Issuer, "https://registry-ui.works.test/oidc/callback",
            "https://registry-gateway.works.test/");
        run.ShouldBe(expected);
    }

    private static string FixtureDirectory([CallerFilePath] string source = "") =>
        Path.GetFullPath(Path.Combine(Path.GetDirectoryName(source)!, "../../infrastructure/works-registry"));
}
