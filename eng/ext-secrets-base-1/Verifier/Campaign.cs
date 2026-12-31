using System.Globalization;
using System.Security.Cryptography;
using Dapr.Client;
using Hexalith.Platform.Agents.Host;
using Hexalith.Platform.Secrets.Runtime;
using static SecretsVerifier.Checks;

namespace SecretsVerifier;

/// <summary>Runs each case against scoped services. The controller supplies challenges and the observer signs readbacks.</summary>
internal sealed class Campaign(Plan plan, ISecretsDaprInvoker invoker, DaprClient client, TimeProvider clock,
    ECDsa control, ECDsa observer, Action recheck)
{
    private string UtcNow() => clock.GetUtcNow().UtcDateTime.ToString("O", CultureInfo.InvariantCulture);

    /// <summary>Builds a receipt only from completed operations and independent readbacks.</summary>
    internal async Task<JsonObject> ExecuteAsync(JsonObject context, CancellationToken token)
    {
        var probe = new AdapterProbe(plan);
        var results = new JsonArray();
        var receipt = new JsonObject { ["context"] = context.DeepClone(), ["started"] = UtcNow(), ["results"] = results };
        foreach (var step in Plan.Cases.OfType<JsonObject>())
        {
            recheck();
            string slot = step!.Text("tenant");
            var request = new JsonObject { ["context"] = context.DeepClone(), ["id"] = step.Text("id") };
            var input = Receipt.Open(await CallAsync("control", "begin", request, token), control);
            var expires = input.Utc("expires");
            Require(JsonNode.DeepEquals(input["request"], request) && input.Utc("observed") <= clock.GetUtcNow()
                && clock.GetUtcNow() < expires && expires - input.Utc("observed") <= TimeSpan.FromSeconds(30), "challenge");
            var caller = new OperationalCaller(plan.Slot("hosts", slot), plan.Slot("callers", slot),
                plan.Slot("tenants", slot), plan.Workloads.Text("operation"), plan.Workloads.Text("revision"));
            // Negative scope cases use separately authenticated contexts. Never use Provider arguments as authority.
            caller = step.Text("scenario") switch
            {
                "caller" => caller with { Subject = plan.Slot("callers", "B") },
                "tenant" when step.Text("operation") == "observer" => caller with { Tenant = plan.Slot("tenants", "B") },
                "operation" => caller with { Operation = "other" },
                _ => caller,
            };
            Require(JsonNode.DeepEquals(input["caller"], System.Text.Json.JsonSerializer.SerializeToNode(caller)), "caller");
            var services = new ServiceCollection();
            services.AddSingleton(clock);
            services.AddSingleton(client);
            services.AddSingleton(invoker);
            services.AddSingleton<IOperationalCallerSource>(new Invocation(caller, expires, clock));
            services.AddAgentsOperationalSecrets(plan.Options(slot));
            await using var container = services.BuildServiceProvider(validateScopes: true);
            await using var scope = container.CreateAsyncScope();
            Require(scope.ServiceProvider.GetService<Hexalith.Platform.Custody.ITrustedEnvelopeReplayRegistrar>() == null
                && scope.ServiceProvider.GetService<Hexalith.Platform.Custody.ISecurityObservationRecorder>() == null
                && scope.ServiceProvider.GetService<Microsoft.Extensions.Logging.ILoggerFactory>() == null
                && scope.ServiceProvider.GetService<Hexalith.Agents.Server.Ports.IAgentCommandDispatcher>() == null, "unexpected-sink");
            var local = await probe.RunAsync(step, scope.ServiceProvider, input["vector"]!, token);
            Require(clock.GetUtcNow() < expires, "caller-expired");
            var completed = clock.GetUtcNow();
            request["resultHash"] = Hash(local.ToJsonString());
            var evidence = await CallAsync("observer", "readback", request, token);
            var proof = Receipt.Open(evidence, observer);
            Require(proof.Text("resultHash") == request.Text("resultHash") && proof.Utc("observed") >= completed
                && proof.Utc("observed") <= clock.GetUtcNow() && clock.GetUtcNow() < expires
                && proof.Text("id") == step.Text("id") && JsonNode.DeepEquals(proof["context"], context)
                && proof.Text("outcome") == local.Text("outcome") && JsonNode.DeepEquals(proof["persisted"], Receipt.Facts(plan, step)),
                "readback");
            results.Add(new JsonObject
            {
                ["id"] = step.Text("id"), ["status"] = "passed", ["result"] = local,
                ["link"] = "urn:sha256:" + Hash(evidence.ToJsonString()), ["evidence"] = evidence,
            });
        }
        recheck();
        receipt["finished"] = UtcNow();
        Receipt.Verify(receipt, context, plan, observer, clock.GetUtcNow());
        return receipt;
    }

    private async Task<JsonNode> CallAsync(string role, string method, JsonNode request, CancellationToken token)
    {
        using var budget = CancellationTokenSource.CreateLinkedTokenSource(token);
        budget.CancelAfter(TimeSpan.FromSeconds(10));
        string? reply = await invoker.InvokeAsync(plan.Installation.Text(role), "secrets-v1/" + method,
            request.ToJsonString(), budget.Token).WaitAsync(budget.Token);
        return Parse(reply ?? throw new Refusal("transport"));
    }
}
