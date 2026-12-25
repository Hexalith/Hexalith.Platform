namespace Hexalith.Platform.Composition;

using System.Text.Json;
using Hexalith.Builds.Tooling.Runtime;

/// <summary>Provides the disposable Parties test run with a single-purpose Memories provisioning identity.</summary>
internal static class PlatformMemoriesTestProvisioning
{
    internal const string Store = "operator-secrets";
    internal const string StoreType = "secretstores.local.file";

    internal static CompositionTokenRequest Identity(CompositionRunPlan plan, TimeSpan remaining) =>
        new("parties-provisioner-" + plan.RunId, [], [], [], false, remaining);

    /// <summary>Writes the Memories operator fixture in the private run directory, scoped to its server sidecar.</summary>
    internal static string WriteComponent(CompositionRunPlan plan, string directory, string appId, DateTimeOffset now)
    {
        if (plan.SelectedTest?.ModuleId != "parties" || plan.PlatformActiveModule != "parties")
            throw new InvalidOperationException("The Memories provisioning fixture requires a Parties test run.");

        TimeSpan remaining = CompositionStartupClock.Remaining(plan.StartupDeadlineUtc, now);
        if (remaining <= TimeSpan.Zero)
            throw new OperationCanceledException("The deadline elapsed before creating the Memories test fixture.");

        // Match the Memories v1 operator artifact. The tenant reader is separate and never gains provisioning rights.
        string subject = Identity(plan, remaining).Subject;
        const string issuer = CompositionEnvironment.TokenIssuer;
        string artifact = JsonSerializer.Serialize(new
        {
            schemaVersion = 1,
            revision = 1,
            revocationMaxAgeSeconds = 60,
            publishedAtUtc = now,
            expiresAtUtc = now.Add(remaining),
            publishedBy = new { issuer, subject = "platform-test-fixture" },
            review = new { changeId = plan.RunId, approvedBy = "synthetic-test-fixture", approvedAtUtc = now, summary = "Prepare the disposable Parties test tenant." },
            workloads = Array.Empty<object>(),
            humanOperators = new[]
            {
                new { issuer, subject, canonicalPrincipal = "system:" + subject, operatorScoped = true, allowedLifecycleOperations = new[] { "TenantProvisioning" } },
            },
            channelRoutes = Array.Empty<object>(),
        });
        string secrets = Path.Combine(directory, "memories-operator.json");
        WritePrivateFile(secrets, JsonSerializer.Serialize(new Dictionary<string, string> { ["operator-identity-artifact"] = artifact }));

        string path = Path.Combine(directory, "memories-operator.yaml");
        WritePrivateFile(path, $$"""
            apiVersion: dapr.io/v1alpha1
            kind: Component
            metadata:
              name: {{Store}}
            spec:
              type: {{StoreType}}
              version: v1
              metadata:
                - name: secretsFile
                  value: {{JsonSerializer.Serialize(secrets)}}
            scopes:
              - {{JsonSerializer.Serialize(appId)}}
            """);
        return path;
    }

    // Preflight and startup can render the same plan. Publish complete, private files on each pass.
    private static void WritePrivateFile(string path, string content)
    {
        string temporary = path + "." + Guid.NewGuid().ToString("N") + ".tmp";
        var options = new FileStreamOptions { Mode = FileMode.CreateNew, Access = FileAccess.Write };
        if (!OperatingSystem.IsWindows()) options.UnixCreateMode = UnixFileMode.UserRead | UnixFileMode.UserWrite;
        try
        {
            using (var stream = new FileStream(temporary, options))
            using (var writer = new StreamWriter(stream))
                writer.Write(content);
            File.Move(temporary, path, overwrite: true);
        }
        finally
        {
            File.Delete(temporary);
        }
    }
}
