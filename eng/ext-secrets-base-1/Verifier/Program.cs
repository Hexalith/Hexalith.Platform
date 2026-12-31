using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using Dapr.Client;
using Hexalith.Platform.Secrets.Runtime;
using static SecretsVerifier.Checks;

namespace SecretsVerifier;

/// <summary>Single public entry point. No transport object exists in preflight.</summary>
internal static class Program
{
    private const string Enrollment = "/etc/hexalith/secrets-v1/";
    private static readonly string Bin = AppContext.BaseDirectory;

    [DllImport("libc")]
    private static extern uint geteuid();

    private static async Task<int> Main(string[] args)
    {
        bool started = false;
        try
        {
            Require(args is ["preflight"] or ["preflight", _] or ["installed"] or ["review", _], "arguments");
            Require(File.Exists("Hexalith.Platform.slnx"), "working-directory");
            string graph = Read(Path.Combine(Bin, "release.json"));
            if (args[0] == "preflight")
            {
                Require(Read(Path.Combine(Bin, "bundle.sha256")).TrimEnd() == BundleHash(), "artifact-drift");
                var offline = new Plan(args.Length == 2 ? args[1] : Plan.Root + "/synthetic", Plan.OfflinePins,
                    false, new DateTimeOffset(2026, 12, 27, 12, 0, 0, TimeSpan.Zero), graph);
                Console.WriteLine($"offline-only {Plan.Id} v1 cases={Plan.Cases.Count} inputs={offline.Inputs} credentials=0 calls=0 receipt=false");
                foreach (var step in Plan.Cases.OfType<JsonObject>())
                {
                    Console.WriteLine($"{step!.Text("id")} Dapr services=[{string.Join(',', Plan.Services(step))}] peers=[{string.Join(',', offline.Dependencies(step))}] expected={step.Text("expected")} reads={step["reads"]} evidence=signed-{step.Text("operation")}-state+loaded+scan");
                }
                return 0;
            }
            Require(OperatingSystem.IsLinux() && Bin == "/opt/hexalith/secrets-v1/", "installation");
            string trusted = Read(Enrollment + "installation.json");
            var enrollment = Parse(trusted);
            var plan = new Plan(Enrollment + "inputs", enrollment["pins"]!, true, DateTimeOffset.UtcNow, graph);
            string register = Read(Enrollment + "agents-register.json");
            var snapshot = Parse(register);
            void Recheck()
            {
                Require(Read(Enrollment + "installation.json") == trusted, "installation-drift");
                Require(register == Read(Enrollment + "agents-register.json"), "register-drift");
                Registration.Check(plan, snapshot, enrollment, geteuid(), DateTimeOffset.UtcNow);
                Require(plan.Profile.IsValid(DateTimeOffset.UtcNow), "profile-expired");
            }
            Recheck();
            Require(Git("rev-parse HEAD") == enrollment.Text("target") && Git("status --porcelain --ignore-submodules=none") == "", "checkout");
            CheckBundle(plan, enrollment);
            using var control = LoadKey(plan, "control");
            using var observer = LoadKey(plan, "observer");
            Require(!control.ExportSubjectPublicKeyInfo().SequenceEqual(observer.ExportSubjectPublicKeyInfo()), "anchor-separation");
            string run = Convert.ToHexStringLower(RandomNumberGenerator.GetBytes(32));
            var context = Receipt.Context(plan, enrollment.Text("harness"), enrollment.Text("target"), run);
            if (args[0] == "review")
            {
                var candidate = Parse(Read(args[1]));
                run = candidate["context"]!.Text("run");
                Require(Digest(run), "run-id");
                context["run"] = run;
                Receipt.Verify(candidate, context, plan, observer, DateTimeOffset.UtcNow);
                Console.WriteLine("review-only signature-and-pin-match calls=0");
                return 0;
            }
            using var budget = new CancellationTokenSource(TimeSpan.FromMinutes(15));
            started = true;
            using var client = new DaprClientBuilder().UseHttpEndpoint("http://127.0.0.1:3500")
                .UseGrpcEndpoint("http://127.0.0.1:50001").Build();
            var campaign = new Campaign(plan, new DaprSecretsInvoker(client), client, TimeProvider.System, control, observer, Recheck);
            var receipt = await campaign.ExecuteAsync(context, budget.Token);
            CheckBundle(plan, enrollment);
            Require(new Plan(Enrollment + "inputs", enrollment["pins"]!, true, DateTimeOffset.UtcNow,
                Read(Path.Combine(Bin, "release.json"))).Inputs == plan.Inputs, "drift");
            Recheck();
            Console.WriteLine(receipt.ToJsonString());
            return 0;
        }
        catch (Exception ex)
        {
            string code = ex is Refusal ? ex.Message : "invalid-or-unavailable";
            Console.Error.WriteLine($"refused check={code} receipt=false" + (started ? "" : " calls=0"));
            return started ? 3 : 2;
        }
    }

    private static string Git(string args)
    {
        var start = new ProcessStartInfo("/usr/bin/git", args) { RedirectStandardOutput = true, RedirectStandardError = true };
        start.Environment.Clear();
        start.Environment["GIT_OPTIONAL_LOCKS"] = "0";
        using var process = Process.Start(start)!;
        var errors = process.StandardError.ReadToEndAsync();
        string output = process.StandardOutput.ReadToEnd();
        process.WaitForExit();
        errors.GetAwaiter().GetResult();
        Require(process.ExitCode == 0, "source");
        return output.Trim();
    }

    private static ECDsa LoadKey(Plan plan, string role)
    {
        string pem = Read(Enrollment + role + ".pem");
        Require(Hash(pem) == plan.Installation["trust"]!.Text(role) && pem.StartsWith("-----BEGIN PUBLIC KEY-----", StringComparison.Ordinal), "anchor");
        var key = ECDsa.Create();
        key.ImportFromPem(pem);
        return key;
    }

    private static string BundleHash()
    {
        var files = new JsonObject();
        foreach (string file in Directory.EnumerateFiles(Bin, "*", SearchOption.AllDirectories).Order(StringComparer.Ordinal))
        {
            if (file == Path.Combine(Bin, "bundle.sha256")) { continue; }
            files.Add(Path.GetRelativePath(Bin, file), Artifact(file));
        }
        return Hash(files.ToJsonString());
    }

    private static void CheckBundle(Plan plan, JsonNode enrollment)
    {
        Require(enrollment.Text("harness") == BundleHash(), "harness");
        var loaded = plan.Installation["loaded"]!;
        Require(Artifact(Path.Combine(Bin, "Hexalith.Agents.Server.dll")) == loaded.Text("agents")
            && Artifact(Path.Combine(Bin, "Hexalith.Platform.Secrets.Runtime.dll")) == loaded.Text("adapter")
            && Artifact(Path.Combine(Bin, "Hexalith.EventStore.Contracts.dll")) == loaded.Text("extensionApi"), "assemblies");
        foreach (var asm in AppDomain.CurrentDomain.GetAssemblies().Where(a => !a.IsDynamic))
        {
            if (asm.GetName().Name!.StartsWith("Hexalith.", StringComparison.Ordinal))
            {
                Require(asm.Location == Path.Combine(Bin, asm.GetName().Name + ".dll"), "loaded");
            }
        }
    }
}
