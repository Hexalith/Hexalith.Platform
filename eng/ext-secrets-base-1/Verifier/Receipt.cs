using System.Security.Cryptography;
using System.Text;
using static SecretsVerifier.Checks;

namespace SecretsVerifier;

/// <summary>Revalidates the run against fresh independent inputs and the complete reviewed case list.</summary>
internal static class Receipt
{
    /// <summary>Bind the evidence to the exact process, source, transport and accepted plan.</summary>
    internal static JsonObject Context(Plan plan, string harness, string target, string run) => new()
    {
        ["id"] = Plan.Id, ["level"] = plan.Installed ? "installed" : "offline-model",
        ["environment"] = plan.Installation.Text("environment"), ["inputs"] = plan.Inputs,
        ["harness"] = harness, ["target"] = target, ["run"] = run,
        ["installation"] = Hash(plan.Installation.ToJsonString()),
    };

    /// <summary>Verifies the exact UTF-8 payload before parsing any owner reply.</summary>
    internal static JsonNode Open(JsonNode envelope, ECDsa key)
    {
        envelope.Fields("payload", "signature");
        string json = envelope.Text("payload");
        Require(key.KeySize == 256 && key.VerifyData(Encoding.UTF8.GetBytes(json),
            Convert.FromBase64String(envelope.Text("signature")), HashAlgorithmName.SHA256), "signature");
        return Parse(json);
    }

    /// <summary>Required readback from the independently enrolled observer, never sent as an expected answer.</summary>
    internal static JsonObject Facts(Plan plan, JsonNode step)
    {
        string slot = step.Text("tenant"), scenario = step.Text("scenario");
        string[] scopes = step.Text("operation") switch
        {
            "manifest" => ["system.ReleaseManifest"],
            "observation" => ["system.SecurityObservation"],
            "isolation" when scenario == "tenant" => [slot + ".TrustedEnvelope", slot + ".ContentDigest"],
            "isolation" or "rotate-digest" => [slot + ".ContentDigest"],
            "profile" or "delivery" or "rotate-envelope" => [slot + ".TrustedEnvelope"],
            _ => [slot + ".ProviderCredential"],
        };
        var persisted = new JsonObject();
        foreach (string scope in scopes)
        {
            JsonNode pin = plan.Versions[scope]!;
            bool rotated = step.Text("operation") is "rotate-digest" or "rotate-envelope" || scenario == "rotation";
            persisted[scope] = new JsonObject
            {
                ["active"] = pin.Text(rotated ? "next" : "current"),
                ["native"] = pin[rotated ? "rotatedNative" : "native"]!.DeepClone(),
                ["original"] = scenario switch
                {
                    "expired" or "technical" or "expiry" when step.Text("operation") != "delivery" => "expired",
                    "removed" => "absent", "missing" when step.Text("operation") == "observer" => "absent", "revoked" => "revoked", "before" => "future",
                    _ => rotated ? "retained" : "active",
                },
            };
        }
        var reads = new JsonArray();
        for (int i = 0; i < step["reads"]!.GetValue<int>(); ++i)
        {
            string scope = scopes.Length == 2 && i >= 4 ? scopes[1] : scopes[0];
            bool rotated = scenario is "rotation" or "redispatch" || scenario == "rotated" && i < 2;
            reads.Add(new JsonObject { ["scope"] = scope,
                ["native"] = plan.Versions[scope]![rotated ? "rotatedNative" : "native"]!.DeepClone() });
        }
        return new JsonObject
        {
            ["dataReads"] = reads,
            ["transport"] = "Dapr/OpenBao-2.6.2", ["reads"] = step["reads"]!.DeepClone(),
            ["scenario"] = scenario, ["tenant"] = slot, ["versions"] = persisted,
            ["inventory"] = Hash(plan.Versions.ToJsonString()), ["workloads"] = Hash(plan.Workloads.ToJsonString()),
            ["dataGrant"] = scenario switch
            {
                "metadataOnly" or "caller" or "operation" or "provider" or "model" or "handle" => "denied",
                "tenant" when step.Text("operation") == "observer" => "denied",
                "midRevocation" or "revocation" => "revoked", "grantDrift" => "changed", _ => "read",
            },
            ["metadataGrant"] = scenario == "expiredLease" ? "expired" : "metadata-only",
            ["loaded"] = Hash(plan.Installation["loaded"]!.ToJsonString()),
            ["wireVectors"] = plan.Installation.Text("vectors"),
            ["scanned"] = "responses,exceptions,logs,traces,events,projections,workflow,evidence",
            ["leaks"] = 0, ["inference"] = 0, ["writes"] = 0, ["unexpectedCalls"] = 0,
        };
    }

    /// <summary>Requires one signed, fresh independent observation per case in order.</summary>
    internal static void Verify(JsonNode receipt, JsonObject context, Plan plan, ECDsa observer, DateTimeOffset now)
    {
        receipt.Fields("context", "started", "finished", "results");
        var start = receipt.Utc("started");
        var end = receipt.Utc("finished");
        Require(JsonNode.DeepEquals(context, receipt["context"]) && context.Text("inputs") == plan.Inputs
            && context.Text("level") == (plan.Installed ? "installed" : "offline-model")
            && plan.Profile.IsValid(start) && plan.Profile.IsValid(now)
            && start <= end && end <= now && now - start < TimeSpan.FromMinutes(15), "run");
        var rows = receipt["results"]!.AsArray();
        Require(rows.Count == Plan.Cases.Count, "incomplete");
        var previous = start;
        for (int i = 0; i < rows.Count; i++)
        {
            var step = Plan.Cases[i]!;
            var row = rows[i]!;
            row.Fields("id", "status", "result", "link", "evidence");
            var local = row["result"]!;
            string[] fields = step.Text("id") switch
            {
                "D1.current.A" or "D2.lifetime300.A" or "D3.redispatch.A" => ["outcome", "delivery"],
                "K1.tenant.A" or "K1.tenant.B" => ["outcome", "delivery", "digest"],
                "K2.rotated.A" or "K2.rotated.B" or "K3.system.A" => ["outcome", "digest"],
                _ => ["outcome"],
            };
            local.Fields(fields);
            Require(local.Text("outcome") == step.Text("expected") && fields.Skip(1).All(f => Digest(local.Text(f))), "result");
            string digest = Hash(row["evidence"]!.ToJsonString());
            Require(row.Text("id") == step.Text("id") && row.Text("status") == "passed"
                && row.Text("link") == "urn:sha256:" + digest, "evidence-link");
            var proof = Open(row["evidence"]!, observer);
            proof.Fields("context", "id", "observed", "source", "outcome", "persisted", "resultHash");
            var at = proof.Utc("observed");
            Require(proof.ToJsonString() == row["evidence"]!.Text("payload"), "encoding");
            Require(JsonNode.DeepEquals(proof["context"], context) && proof.Text("id") == step.Text("id")
                && proof.Text("source") == (plan.Installed ? "installed" : "offline-model")
                && proof.Text("outcome") == step.Text("expected") && proof.Text("resultHash") == Hash(local.ToJsonString())
                && previous <= at && at <= end && JsonNode.DeepEquals(proof["persisted"], Facts(plan, step)), "readback");
            previous = at;
        }
    }
}
