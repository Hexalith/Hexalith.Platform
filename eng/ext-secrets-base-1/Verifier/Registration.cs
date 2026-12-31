using System.Globalization;
using System.Text.RegularExpressions;
using static SecretsVerifier.Checks;

namespace SecretsVerifier;

/// <summary>Checks an independently mounted register snapshot against the accepted installation.</summary>
internal static class Registration
{
    /// <summary>Only this command may exercise the service.</summary>
    internal const string Command = "dotnet /opt/hexalith/secrets-v1/SecretsVerifier.dll installed";
    /// <summary>Current contract represented by all nine fields.</summary>
    internal static JsonObject Record(string target, string date, string inputs, string harness) => new()
    {
        ["Owner"] = "Platform Maintainer", ["Repository"] = "Hexalith.Platform",
        ["RequiredArtifact"] = "Dapr/OpenBao 2.6.2 + operational envelope, digest, observation, SoloOperatorV1 and Provider observer",
        ["TargetVersionOrCommit"] = target, ["TargetIntegrationDate"] = date,
        ["CompatibilityContractAndVerificationCommand"] = new JsonObject
        {
            ["id"] = Plan.Id, ["contract"] = "AD-9/14/16/17/21/22/29/30:v1", ["command"] = Command,
            ["inputs"] = inputs, ["harness"] = harness, ["workingDirectory"] = "Hexalith.Platform",
        },
        ["RequiredEvidenceLevel"] = "Installed Level 4", ["AcceptedStatus"] = "Committed",
        ["ConsumingStories"] = "5.26 5.27 5.5 5.6 5.7 5.8 6.1 6.3 6.4 7.3 8.4 RQ-R0 RQ-R1a RQ-R1b",
    };

    /// <summary>Requires a dated, exact owner decision. No caller assertion or status write.</summary>
    internal static void Check(Plan plan, JsonNode register, JsonNode enrollment, uint uid, DateTimeOffset now)
    {
        var record = register["record"]!;
        string target = enrollment.Text("target");
        string date = enrollment.Text("date");
        Require(Digest(target, 40) && Digest(enrollment.Text("harness")) && DateOnly.TryParseExact(date, "yyyy-MM-dd",
            CultureInfo.InvariantCulture, DateTimeStyles.None, out _), "target");
        Require(JsonNode.DeepEquals(record, Record(target, date, plan.Inputs, enrollment.Text("harness")))
            && register.Text("decision") == "Accepted" && register.Text("by") == "Platform Maintainer"
            && register.Utc("acceptedAt") <= now && now < register.Utc("expires")
            && Regex.IsMatch(register.Text("source"), @"\Ahttps://github\.com/Hexalith/Hexalith\.Agents/blob/[a-f0-9]{40}/_bmad-output/initiative-agents/external-dependency-register\.md(#[a-z0-9-]+)?\z")
            && register.Text("installation") == plan.Installation.Text("environment")
            && register.Text("vectors") == plan.Installation.Text("vectors")
            && register["confirmedByAgents"]!.GetValue<bool>(), "acceptance");
        Require(uid > 0 && uid == enrollment["uid"]!.GetValue<uint>() && uid == register["ownerUid"]!.GetValue<uint>(), "owner");
        string[] peers = plan.Dependencies();
        var joint = new List<string>();
        foreach (string peer in peers)
        {
            var actual = register["peers"]?[peer];
            var expected = enrollment["peers"]?[peer];
            Require(actual != null && expected != null && JsonNode.DeepEquals(actual["binding"], expected)
                && Digest(expected.Text("inputs")) && Digest(expected.Text("target"), 40)
                && expected.Text("installation") == plan.Installation.Text("environment")
                && !string.IsNullOrWhiteSpace(expected.Text("owner")) && !string.IsNullOrWhiteSpace(expected.Text("command"))
                && now < actual.Utc("expires"), "peer-target");
            if (actual!.Text("status") == "Committed") { joint.Add(peer); }
            else { Require(actual!.Text("status") == "Available" && actual!["passing"]!.GetValue<bool>(), "peer-status"); }
        }
        if (joint.Count == 0) { return; }
        var procedure = register["joint"] ?? throw new Refusal("joint-decision");
        Require(JsonNode.DeepEquals(procedure, enrollment["joint"]) && procedure.Text("decision") == "Approved"
            && procedure.Text("criteria") == "all-cases-pass" && procedure.Utc("approvedAt") <= now && now < procedure.Utc("expires")
            && procedure["mutuallyDependent"]!.GetValue<bool>(), "joint-decision");
        var participants = procedure["participants"]!;
        joint.Add(Plan.Id);
        participants.Fields(joint.ToArray());
        var order = procedure["order"]!.AsArray().Select(v => v!.GetValue<string>()).ToArray();
        Require(order.Order().SequenceEqual(joint.Order()) && procedure.Text("current") == Plan.Id, "joint-order");
        foreach (string predecessor in order.TakeWhile(id => id != Plan.Id))
        {
            var completed = register["completed"]?[predecessor] ?? throw new Refusal("joint-progress");
            Require(completed.Text("decision") == "passed" && Digest(completed.Text("receipt"))
                && JsonNode.DeepEquals(completed["binding"], enrollment["peers"]![predecessor])
                && completed.Utc("at") >= procedure.Utc("approvedAt") && completed.Utc("at") <= now, "joint-progress");
        }
        foreach (string id in joint)
        {
            var binding = id == Plan.Id ? record : enrollment["peers"]![id]!;
            Require(JsonNode.DeepEquals(participants[id]!["binding"], binding)
                && participants[id]!.Text("approvedBy") == binding.Text(id == Plan.Id ? "Owner" : "owner"), "joint-owner");
        }
    }
}
