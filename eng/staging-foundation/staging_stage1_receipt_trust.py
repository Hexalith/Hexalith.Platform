#!/usr/bin/env python3
"""Offline Story 4.14 receipt checks against independently pinned policy and run records."""

import argparse
import hashlib
from pathlib import Path
import re
import subprocess
import sys
import tempfile

import candidate
import staging_stage1_prep as prep
import staging_stage1_successor as successor


JOBS = ("apply", "observer")
WITNESS = "retentionWitness"
NAMESPACES = {
    "apply": "hexalith-s414-stage1-apply-evidence-v1",
    "observer": "hexalith-s414-stage1-observer-evidence-v1",
    WITNESS: "hexalith-s414-stage1-retention-evidence-v1",
}
SHARED = ("packetSha256", "decisionSha256", "planSha256", "manifestSha256",
          "targetAttemptId", "windowStartUtc", "windowEndUtc")
JOB_PINS = ("definitionSha256", "runtimeSha256", "triggerSha256", "approvedInputsSha256")


def fields(value, names):
    prep.require(isinstance(value, dict) and set(value) == set(names), "unexpected or incomplete evidence fields")


def matches(value, expected, label):
    prep.require(candidate.encoded(value) == candidate.encoded(expected), label)


def identifier(value):
    return isinstance(value, str) and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.@+-]{0,127}", value) is not None


def fingerprint(key):
    blob = prep.unb64(key)
    prep.require(len(blob) == 51 and blob.startswith(b"\x00\x00\x00\x0bssh-ed25519\x00\x00\x00\x20")
                 and prep.b64(blob) == key, "canonical Ed25519 public key required")
    return "SHA256:" + prep.b64(hashlib.sha256(blob).digest()).rstrip("=")


def check_policy(policy, start, end):
    fields(policy, ("kind", "version", "authority", "registry", "store", "auditAuthority", "retentionVersion",
                    "minimumRetentionSeconds", "retentionStartEvent", "signers", "jobs"))
    duration = policy["minimumRetentionSeconds"]
    prep.require(policy["kind"] == "s414-receipt-policy-v1" and type(duration) is int and duration > 0
                 and policy["retentionStartEvent"] == "writtenAtUtc"
                 and all(identifier(policy[k]) for k in ("version", "authority", "registry", "store",
                                                          "auditAuthority", "retentionVersion")),
                 "invalid trust or retention policy")
    fields(policy["signers"], NAMESPACES)
    keys = {prep.FINGERPRINT, fingerprint(prep.PUBLIC_KEY)}
    principals = {prep.SIGNER, prep.ADMIN, *prep.PRINCIPALS.values()}
    for role, namespace in NAMESPACES.items():
        signer = policy["signers"][role]
        fields(signer, ("namespace", "principal", "publicKey", "fingerprint", "validFromUtc", "validUntilUtc",
                        "revocationAuthority"))
        key = fingerprint(signer["publicKey"])
        principal = signer["principal"]
        prep.require(signer["namespace"] == namespace and key == signer["fingerprint"] and key not in keys
                     and identifier(principal) and principal not in principals and identifier(signer["revocationAuthority"])
                     and prep.parse_utc(signer["validFromUtc"]) <= start < end <= prep.parse_utc(signer["validUntilUtc"]),
                     "untrusted, overlapping or inactive receipt signer")
        keys.add(key)
        principals.add(principal)
    fields(policy["jobs"], JOBS)
    for job in policy["jobs"].values():
        fields(job, ("serviceIdentity", "sourceRevision", *JOB_PINS))
        prep.require(identifier(job["serviceIdentity"]) and re.fullmatch(r"[0-9a-f]{40}", job["sourceRevision"])
                     and all(prep.sha256_field(job[key]) for key in JOB_PINS), "invalid workload pins")
    prep.require(policy["jobs"]["apply"]["serviceIdentity"] != policy["jobs"]["observer"]["serviceIdentity"],
                 "distinct workload identities required")


def verify_detached(signer, raw, signature):
    # The allowlist comes exclusively from check_policy, never from a statement.
    principal, namespace = signer["principal"], signer["namespace"]
    entry = f'{principal} namespaces="{namespace}" ssh-ed25519 {signer["publicKey"]}\n'
    with tempfile.TemporaryFile() as allowed, tempfile.TemporaryFile() as detached:
        allowed.write(entry.encode())
        detached.write(signature)
        allowed.seek(0)
        detached.seek(0)
        prep.command(["/usr/bin/ssh-keygen", "-Y", "verify", "-f", f"/proc/self/fd/{allowed.fileno()}",
                      "-I", principal, "-n", namespace, "-s", f"/proc/self/fd/{detached.fileno()}"],
                     raw, label="receipt signature verification failed", fds=(allowed.fileno(), detached.fileno()))


def check_statement(role, policy, record, expected, root):
    bundle = record["statements"][role]
    fields(bundle, ("statement", "signature", "signedAtUtc"))
    _, raw = prep.verified_ref(bundle["statement"], root)
    _, signature = prep.verified_ref(bundle["signature"], root)
    verify_detached(policy["signers"][role], raw, signature)
    matches(prep.object_json(raw), {"kind": "s414-evidence-statement-v1", "role": role,
                                    "anchor": record["anchor"], "signedAtUtc": bundle["signedAtUtc"], **expected},
            "signed receipt statement binding mismatch")
    return prep.parse_utc(bundle["signedAtUtc"])


def check_jobs(policy, record, applied, readback, root):
    fields(record["workloads"], JOBS)
    witnesses = record["statements"]
    times = {}
    run_ids = set()
    for role, receipt in (("apply", applied), ("observer", readback)):
        ref = record["workloads"][role]
        workload = successor.load_ref(ref, root)
        job_id = workload["jobRunId"]
        prep.require(identifier(job_id) and job_id not in run_ids, "invalid or repeated job run")
        run_ids.add(job_id)
        job = {"jobRunId": job_id, "startedAtUtc": receipt["startedAtUtc"], "observedAtUtc": receipt["observedAtUtc"]}
        matches(workload, {"kind": "s414-protected-workload-v1", "role": role, "anchor": record["anchor"],
                           "pins": policy["jobs"][role], "authenticated": True, **job},
                "protected workload binding mismatch")
        expected = {**job, "workloadSha256": ref["sha256"], "applyReceiptSha256": readback["applyReceipt"]["sha256"]}
        if role == "apply":
            expected.update(preDryRunSha256=applied["preDryRun"]["sha256"], preCreateSha256=applied["preCreate"]["sha256"])
        else:
            expected.update(applyStatementSha256=witnesses["apply"]["statement"]["sha256"],
                            applySignatureSha256=witnesses["apply"]["signature"]["sha256"],
                            readbackSha256=record["readback"]["sha256"], reviewsSha256=readback["permissionReviews"]["sha256"],
                            observerFingerprint=readback["before"]["selfSubjectReview"]["credentialPublicIdentitySha256"],
                            observerNotAfterUtc=readback["observerNotAfterUtc"])
        signed = check_statement(role, policy, record, expected, root)
        prep.require(prep.parse_utc(receipt["observedAtUtc"]) <= signed, "job signed before observation")
        times[role] = signed
    prep.require(times["apply"] <= prep.parse_utc(readback["startedAtUtc"]), "observer predates signed apply receipt")
    return times


def evidence_files(policy_ref, record, packet, applied, readback, root):
    """Derive mandatory evidence from validated references, independently of the archive inventory."""
    refs = packet["evidence"]
    evidence = [policy_ref, record["packet"], *record["decision"].values(), record["readback"], record["validation"],
                readback["applyReceipt"], readback["permissionReviews"], applied["preDryRun"], applied["preCreate"],
                *record["workloads"].values()]
    for role in JOBS:
        evidence.extend(record["statements"][role][k] for k in ("statement", "signature"))
    for name, ref in refs.items():
        evidence.extend(ref.values() if name == "currentRecoveryPoint" else [ref])
    plan = successor.load_ref(refs["plan"], root)
    directory = Path(refs["accessBootstrapManifest"]["path"]).parent
    prep.require([item["path"] for item in plan["manifests"]] == list(candidate.FILES),
                 "incomplete manifest inventory")
    evidence.extend({"path": (directory / item["path"]).as_posix(), "sha256": item["sha256"]}
                    for item in plan["manifests"])
    issued = successor.load_ref(refs["operationalIssuance"], root)
    evidence.extend(issued["signedDecision"].values())
    issuance = successor.load_ref(issued["signedDecision"]["authorization"], root)
    evidence.extend(issuance["artifacts"].values())
    evidence.extend(issuance["prerequisiteEvidence"].values())
    evidence.append(issuance["administratorSignatory"]["allowedSigners"])
    prior = successor.load_ref(refs["earlierCredentialDisposition"], root)
    evidence.extend(item["fenceEvidence"] for item in prior["credentials"] if item.get("fenceEvidence"))
    target = successor.load_ref(refs["targetObservation"], root)
    evidence.extend(target["sources"].values())
    files = {}
    for ref in evidence:
        path, raw = prep.verified_ref(ref, root)
        name = path.relative_to(root).as_posix()
        # The signed issuer and target can point to the same checked source file.
        prep.require(name == ref["path"] and (name not in files or files[name] == raw), "ambiguous evidence path")
        files[name] = raw
    return files


def check_versions(entries, files, duration, earliest, latest, now):
    fields(entries, files)
    for name, raw in files.items():
        item = entries[name]
        fields(item, ("version", "readbackVersion", "sha256", "readbackSha256", "bytes", "writtenAtUtc",
                      "retainUntilUtc", "mode", "encrypted"))
        written = prep.parse_utc(item["writtenAtUtc"])
        until = prep.parse_utc(item["retainUntilUtc"])
        prep.require(identifier(item["version"]) and item["version"].lower() not in ("latest", "null")
                     and item["version"] == item["readbackVersion"]
                     and item["sha256"] == item["readbackSha256"] == prep.sha(raw)
                     and type(item["bytes"]) is int and item["bytes"] == len(raw)
                     and item["mode"] == "COMPLIANCE" and item["encrypted"] is True
                     and earliest <= written <= latest and now < until
                     and (until - written).total_seconds() >= duration, "protected evidence version or retention mismatch")


def check_archive(policy, record, files, times, readback, validated, now, root):
    inventory = successor.load_ref(record["inventory"], root)
    fields(inventory, ("kind", "anchor", "store", "retentionVersion", "objects", "readbackAtUtc", "audit"))
    read_at = prep.parse_utc(inventory["readbackAtUtc"])
    prep.require(inventory["kind"] == "s414-protected-inventory-v1" and inventory["anchor"] == record["anchor"]
                 and inventory["store"] == policy["store"] and inventory["retentionVersion"] == policy["retentionVersion"]
                 and validated <= read_at <= now, "archive policy, run or timing mismatch")
    audit = successor.load_ref(inventory["audit"], root)
    matches(audit, {"kind": "s414-retention-audit-v1", "authority": policy["auditAuthority"],
                    "anchor": record["anchor"], "store": policy["store"], "readbackAtUtc": inventory["readbackAtUtc"],
                    "objectsSha256": prep.sha(candidate.encoded(inventory["objects"])),
                    "signers": {r: policy["signers"][r]["fingerprint"] for r in JOBS},
                    "workloads": record["workloads"]}, "retention audit mismatch")
    duration = policy["minimumRetentionSeconds"]
    check_versions(inventory["objects"], files, duration, prep.parse_utc(record["registeredAtUtc"]), read_at, now)
    for role, receipt, deadline in (("apply", readback["applyReceipt"], prep.parse_utc(readback["startedAtUtc"])),
                                    ("observer", record["readback"], read_at)):
        statement = record["statements"][role]
        for ref in (receipt, statement["statement"], statement["signature"]):
            written = prep.parse_utc(inventory["objects"][ref["path"]]["writtenAtUtc"])
            prep.require(times[role] <= written <= deadline, "signed job evidence archived out of sequence")
    validation_entry = inventory["objects"][record["validation"]["path"]]
    prep.require(validated <= prep.parse_utc(validation_entry["writtenAtUtc"]), "archived validation predates check")
    signed = check_statement(WITNESS, policy, record, {
        "inventorySha256": record["inventory"]["sha256"], "readbackAtUtc": inventory["readbackAtUtc"],
        "audit": inventory["audit"]}, root)
    prep.require(read_at <= signed <= prep.parse_utc(record["statusCheckedAtUtc"]), "invalid witness chronology")
    closing = {}
    witness = record["statements"][WITNESS]
    for ref in (record["inventory"], inventory["audit"], witness["statement"], witness["signature"]):
        path, raw = prep.verified_ref(ref, root)
        prep.require(ref["path"] == path.relative_to(root).as_posix()
                     and ref["path"] not in files and ref["path"] not in closing, "ambiguous witness reference")
        closing[ref["path"]] = raw
    check_versions(record["sealedVersions"], closing, duration, read_at, now, now)
    for key in ("statement", "signature"):
        entry = record["sealedVersions"][witness[key]["path"]]
        prep.require(signed <= prep.parse_utc(entry["writtenAtUtc"]), "archived witness predates signing")
    return len(files) + len(closing)


def validate(policy_ref, record_ref, *, root=prep.ROOT):
    """Both digest pins must come from outside the untrusted receipt collection."""
    policy = successor.load_ref(policy_ref, root)
    record = successor.load_ref(record_ref, root)
    fields(record, ("kind", "anchor", "registry", "registeredAtUtc", "uniqueRun", "signerStatus",
                    "statusCheckedAtUtc", "statusValidUntilUtc", "separation", "packet", "decision", "readback",
                    "validation", "validatedAtUtc", "workloads", "statements", "inventory", "sealedVersions"))
    fields(record["statements"], NAMESPACES)
    fields(record["decision"], ("attestation", "signature"))
    anchor = record["anchor"]
    fields(anchor, (*SHARED, "runId", "clusterUid", "policySha256", "decisionSignatureSha256"))
    start, end = (prep.parse_utc(anchor[k]) for k in ("windowStartUtc", "windowEndUtc"))
    check_policy(policy, start, end)
    now = prep.utcnow()
    registered = prep.parse_utc(record["registeredAtUtc"])
    validated = prep.parse_utc(record["validatedAtUtc"])
    checked = prep.parse_utc(record["statusCheckedAtUtc"])
    status_end = prep.parse_utc(record["statusValidUntilUtc"])
    prep.require(record["kind"] == "s414-protected-run-v1" and identifier(anchor["runId"])
                 and anchor["policySha256"] == policy_ref["sha256"] and record["registry"] == policy["registry"]
                 and record["uniqueRun"] is True and registered <= start <= validated <= checked <= now < end
                 and now < status_end and record["signerStatus"] == dict.fromkeys(NAMESPACES, "active"),
                 "untrusted run, inactive signer or stale controller evidence")
    matches(record["separation"], {"applyControlsObserver": False, "applyControlsSigner": False,
                                   "workerControlsRetention": False}, "independent control evidence required")

    packet_path, packet_raw = prep.verified_ref(record["packet"], root)
    readback_path, readback_raw = prep.verified_ref(record["readback"], root)
    result = successor.validate_readback(packet_path, record["decision"], readback_path, root=root)
    prep.require(result["packetSha256"] == record["packet"]["sha256"]
                 and result["readbackSha256"] == record["readback"]["sha256"]
                 and anchor["decisionSignatureSha256"] == record["decision"]["signature"]["sha256"]
                 and anchor["clusterUid"] == prep.CLUSTER_UID and all(anchor[k] == result[k] for k in SHARED),
                 "protected run differs from validated packet or receipts")
    _, validation_raw = prep.verified_ref(record["validation"], root)
    prep.require(validation_raw == candidate.encoded(result), "retained validation differs from offline readback")
    readback = prep.object_json(readback_raw)
    applied = successor.load_ref(readback["applyReceipt"], root)
    times = check_jobs(policy, record, applied, readback, root)
    prep.require(times["observer"] <= validated, "validation predates observer signature")
    files = evidence_files(policy_ref, record, prep.object_json(packet_raw), applied, readback, root)
    count = check_archive(policy, record, files, times, readback, validated, now, root)
    prep.require(now <= prep.utcnow() < min(end, status_end), "time or signer status changed during validation")
    return {**successor.FLAGS, "kind": "s414-offline-receipt-trust-check-v1",
            "policySha256": policy_ref["sha256"], "recordSha256": record_ref["sha256"],
            "readbackSha256": result["readbackSha256"], "protectedVersionCount": count,
            "offlineValidationPassed": True, "receiptProvenanceVerified": False,
            "independentObserverCustody": False, "effectiveFenceVerified": False, "issuanceAuthorized": False}


def main(argv=None, *, root=prep.ROOT):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("policy", "record"):
        parser.add_argument("--" + name, required=True)
        parser.add_argument("--" + name + "-sha256", required=True, help="independently obtained digest pin")
    args = parser.parse_args(argv)
    try:
        result = validate({"path": args.policy, "sha256": args.policy_sha256},
                          {"path": args.record, "sha256": args.record_sha256}, root=root)
    except (prep.Refusal, candidate.ERROR, OSError, ValueError, TypeError, KeyError, AttributeError,
            OverflowError, RecursionError, subprocess.SubprocessError):
        print("refused: invalid or incomplete Stage 1 trust or retention evidence", file=sys.stderr)
        return 2
    sys.stdout.write(candidate.encoded(result).decode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
