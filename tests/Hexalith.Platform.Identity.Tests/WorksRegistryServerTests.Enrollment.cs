namespace Hexalith.Platform.Identity.Tests;

using System.Diagnostics;
using System.Security.Cryptography;
using System.Text.Json;
using Shouldly;

public sealed partial class WorksRegistryServerTests
{
    [Fact]
    public async Task PrivateOperatorObservationsConfirmBothIdentitySelections()
    {
        if (!OperatingSystem.IsLinux()) return;

        var start = new ProcessStartInfo("/usr/bin/python3")
        {
            WorkingDirectory = FixtureDirectory(),
            UseShellExecute = false,
            RedirectStandardOutput = true,
            RedirectStandardError = true,
            ArgumentList =
            {
                "-I", "-B", "-c",
                "import sys; sys.path.insert(0, '.'); import enrollment_fixtures; " +
                "sys.stdout.buffer.write(enrollment_fixtures.fixture_check())",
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
        var observations = JsonSerializer.Deserialize<WorksRegistryObservation[]>(await output, new JsonSerializerOptions
        {
            AllowDuplicateProperties = false,
            UnmappedMemberHandling = System.Text.Json.Serialization.JsonUnmappedMemberHandling.Disallow,
            RespectRequiredConstructorParameters = true,
        }).ShouldNotBeNull();
        observations.Length.ShouldBe(2);

        static Guid FixtureId(int value) => Guid.Parse($"00000000-0000-0000-0000-{value:x12}");
        var run = new WorksRegistryRun(
            FixtureId(1), FixtureId(2), FixtureId(3), FixtureId(4),
            new DateTimeOffset(2031, 1, 2, 11, 57, 0, TimeSpan.Zero),
            new DateTimeOffset(2031, 1, 2, 12, 50, 0, TimeSpan.Zero),
            TimeSpan.FromMinutes(5), FixtureId(5).ToString(), "sdk415-tree-q131-01", Issuer,
            "https://registry-ui.works.test/oidc/callback", "https://registry-gateway.works.test/");
        (observations[0].Selection.SigningKey == observations[1].Selection.SigningKey).ShouldBeFalse();
        for (int n = 1; n <= 2; n++)
        {
            var observation = observations[n - 1];
            byte[] key = Convert.FromBase64String(observation.Selection.SigningKey);
            using var rsa = RSA.Create();
            rsa.ImportSubjectPublicKeyInfo(key, out int read);
            read.ShouldBe(key.Length);
            rsa.KeySize.ShouldBeGreaterThanOrEqualTo(2048);
            var expected = new WorksRegistryStart(run, n, FixtureId(500 + n), FixtureId(510 + n),
                Convert.ToBase64String(rsa.ExportSubjectPublicKeyInfo()),
                $"q131-s{n}-task", $"q131-s{n}-parent", $"q131-s{n}-child");
            observation.Confirms(expected, FixtureId(520 + n).ToString()).ShouldBeTrue();
            observation.Confirms(expected, FixtureId(523 - n).ToString()).ShouldBeFalse();
        }
    }
}
