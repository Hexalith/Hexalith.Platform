"""In-memory Story 4.14 correlation rehearsal. No live inputs, credentials or signing."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[5] / "eng/staging-foundation"))
import candidate
import staging_stage1_prep as prep
import staging_stage1_receipt_trust as trust


ROLES = ("owner", "routineAdministrator", "policyAdministrator", "registry", "collector",
         "policyMonitor", "requestSource", "intake", "witnessReader", "sealReader",
         "apply", "observer", "applySigner", "observerSigner", "retentionWitness")
PHASES = ("primary", "seal")
STREAMS = ("requests", "operations", "policy")
OPERATIONS = ("PutObject", "GetObject", "GetObjectRetention")
MINIMUM = 2592000


def require(condition):
    prep.require(condition, "synthetic audit mismatch")


def digest(value):
    return prep.sha(candidate.encoded(value))


def key_for(run, category, path, raw):
    return f"s414/stage1/qualification/{run}/{category}/{prep.sha(path.encode())}/{prep.sha(raw)}"


def check_roles(roles):
    trust.fields(roles, ROLES)
    for field in ("principal", "controlDomain"):
        values = [roles[role][field] for role in ROLES]
        require(all(trust.identifier(v) for v in values) and len(set(values)) == len(values))
    for role, binding in roles.items():
        trust.fields(binding, ("principal", "controlDomain", "canEditBucketPolicy"))
        require(binding["canEditBucketPolicy"] is (role == "owner"))


def check_stream(rows, checkpoint, source, start, end, deadline):
    # The checkpoint is a separate, simulated source commitment, never supplied by a row.
    require(type(rows) is list)
    delivered = checkpoint["receivedAtUtc"]
    require(prep.parse_utc(end) <= prep.parse_utc(delivered) <= prep.parse_utc(deadline))
    expected = {"source": source, "fromUtc": start, "throughUtc": end, "receivedAtUtc": delivered,
                "count": len(rows), "sha256": digest(rows)}
    trust.matches(checkpoint, expected, "source coverage mismatch")
    for number, row in enumerate(rows, 1):
        require(type(row["seq"]) is int and row["seq"] == number)


def by_transaction(rows):
    result = {}
    for row in rows:
        tx = row["txid"]
        require(trust.identifier(tx) and tx not in result)
        result[tx] = row
    return result


def correlate(scope, phase, files, versions, streams, pins, seen):
    """Compare independently supplied source checkpoints, version inventory and expected bytes."""
    roles = scope["roles"]
    start, end = scope["intervals"][phase]
    lo, hi = prep.parse_utc(start), prep.parse_utc(end)
    trust.fields(streams, STREAMS)
    trust.fields(pins, STREAMS)
    deadline = scope["witnessAtUtc"] if phase == "primary" else scope["decisionAtUtc"]
    # Keep the independent monitor active while final object logs are delivered.
    policy_end = end if phase == "primary" else deadline
    for stream, authority in zip(STREAMS, ("requestSource", "registry", "policyMonitor"), strict=True):
        through = policy_end if stream == "policy" else end
        check_stream(streams[stream], pins[stream], roles[authority]["principal"], start, through, deadline)
    # A quiet interval requires both boundaries and an independent complete change journal.
    policy = [{"seq": n, "boundary": boundary, "atUtc": time, "scopeSha256": digest(scope),
               "policySha256": scope["policySha256"], "generation": scope["generation"]}
              for n, boundary, time in ((1, "open", start), (2, "close", policy_end))]
    trust.matches(streams["policy"], policy, "policy change or missing coverage")
    classes = scope["classes"][phase]
    trust.fields(files, classes)
    trust.check_versions(versions, files, MINIMUM, lo, hi, prep.parse_utc(scope["decisionAtUtc"]))
    requests = by_transaction(streams["requests"])
    operations = by_transaction(streams["operations"])
    require(requests.keys() == operations.keys() and not seen.intersection(requests))
    seen.update(requests)
    expected = {(path, action) for path in files for action in OPERATIONS}
    for tx, op in operations.items():
        path, action = op["path"], op["action"]
        require((path, action) in expected)
        expected.remove((path, action))
        item = versions[path]
        key = key_for(scope["runId"], classes[path], path, files[path])
        reader = "witnessReader" if phase == "primary" else "sealReader"
        actor = roles["intake" if action == "PutObject" else reader]["principal"]
        at = prep.parse_utc(op["atUtc"])
        written = prep.parse_utc(item["writtenAtUtc"])
        require(lo <= written <= at < hi and (action != "PutObject" or at == written))
        shared = {"txid": tx, "action": action, "atUtc": op["atUtc"], "status": 200,
                  "project": scope["project"], "bucket": scope["bucket"], "key": key}
        request = requests[tx]
        trust.matches(request, {**shared, "seq": request["seq"]}, "request mismatch")
        trust.matches(op, {**shared, "seq": op["seq"], "actor": actor, "path": path,
                           "runId": scope["runId"], "scopeSha256": digest(scope),
                           "version": item["version"], "versionRecordSha256": digest(item)},
                      "protected operation mismatch")
    require(not expected)
    return digest({"phase": phase, "scopeSha256": digest(scope), "objectsSha256": digest(versions),
                   "sourceCheckpoints": pins})


def check_primary_references(scope, versions, closing):
    audit = prep.object_json(closing["audit.json"])
    inventory = prep.object_json(closing["inventory.json"])
    anchor = scope["anchor"]
    require(anchor["runId"] == scope["runId"] and anchor["policySha256"] == scope["policySha256"])
    common = {"anchor": anchor, "store": scope["bucket"], "readbackAtUtc": scope["intervals"]["primary"][1]}
    trust.matches(audit, {**common, "kind": "s414-retention-audit-v1",
                          "authority": scope["roles"]["collector"]["principal"],
                          "objectsSha256": digest(versions), "signers": scope["signers"],
                          "workloads": scope["workloads"]}, "audit reference mismatch")
    trust.matches(inventory, {**common, "kind": "s414-protected-inventory-v1",
                              "retentionVersion": scope["retentionVersion"], "objects": versions,
                              "audit": {"path": "audit.json", "sha256": prep.sha(closing["audit.json"])}},
                  "inventory reference mismatch")


def rehearse(scope, scope_pin, files, versions, evidence, checkpoints):
    """Check synthetic records only. No output can grant operational authority."""
    require(scope["kind"] == "synthetic-s414-audit" and scope["runId"].startswith("fixture-"))
    require(digest(scope) == scope_pin)
    check_roles(scope["roles"])
    for value in (scope["classes"], scope["intervals"], files, versions, evidence, checkpoints):
        trust.fields(value, PHASES)
    require(set(scope["classes"]["primary"].values()) == {"inputs", "apply", "observer", "validation"})
    require(scope["classes"]["seal"] == {"inventory.json": "inventory", "audit.json": "audit",
                                         "witness.json": "witness", "witness.sig": "witness"})
    require(not set(files["primary"]).intersection(files["seal"]))
    check_primary_references(scope, versions["primary"], files["seal"])
    start, cut = scope["intervals"]["primary"]
    resume, finish = scope["intervals"]["seal"]
    require(cut == resume)
    times = [prep.parse_utc(t) for t in (start, cut, scope["witnessAtUtc"], finish,
                                        scope["decisionAtUtc"], scope["deadlineUtc"])]
    require(times[0] < times[1] <= times[2] < times[3] <= times[4] < times[5])
    ready = max(prep.parse_utc(pin["receivedAtUtc"]) for pin in checkpoints["primary"].values())
    for name in ("audit.json", "inventory.json"):
        require(ready <= prep.parse_utc(versions["seal"][name]["writtenAtUtc"]))
    for name in ("witness.json", "witness.sig"):
        require(prep.parse_utc(versions["seal"][name]["writtenAtUtc"]) >= times[2])
    seen = set()
    links = {}
    for phase in PHASES:
        links[phase] = correlate(scope, phase, files[phase], versions[phase], evidence[phase],
                                 checkpoints[phase], seen)
    # Link the two external collection records without adding fields to receipt v1.
    binding = {"phaseDigests": links, "auditSha256": prep.sha(files["seal"]["audit.json"]),
               "inventorySha256": prep.sha(files["seal"]["inventory.json"])}
    return {"syntheticConsistency": True, "transactions": len(seen), "bindingSha256": digest(binding),
            "independentAuditCoverageVerified": False, "administratorSeparationVerified": False,
            "storageChangesAuthorized": False, "issuanceAuthorized": False, "stage1Released": False}
