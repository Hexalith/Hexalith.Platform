using System.Runtime.Loader;
using System.Security.Cryptography;
using System.Text.Json;

// The runtime requires this exact global type name for DOTNET_STARTUP_HOOKS.
/// <summary>Observes the published validation process without loading or resolving any owner assembly.</summary>
internal static class StartupHook
{
    /// <summary>Report every loaded Contracts body once validation has finished.</summary>
    public static void Initialize()
    {
        string path = Environment.GetEnvironmentVariable("PLATFORM_TEST_CONTRACTS_RECEIPT")
            ?? throw new InvalidOperationException("Missing Contracts observation path.");
        Environment.SetEnvironmentVariable("DOTNET_STARTUP_HOOKS", null);
        Environment.SetEnvironmentVariable("PLATFORM_TEST_CONTRACTS_RECEIPT", null);
        AppDomain.CurrentDomain.ProcessExit += (_, _) =>
        {
            var bodies = AppDomain.CurrentDomain.GetAssemblies()
                .Where(a => a.GetName().Name == "Hexalith.EventStore.Contracts")
                .Select(a => new
                {
                    a.Location, a.FullName, context = AssemblyLoadContext.GetLoadContext(a)?.Name,
                    sha256 = Convert.ToHexStringLower(SHA256.HashData(File.ReadAllBytes(a.Location))),
                });
            File.WriteAllText(path, JsonSerializer.Serialize(bodies));
        };
    }
}
