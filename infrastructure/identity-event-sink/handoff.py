"""Generate and verify Story 4.33 offline sink review report and in-memory Story 4.30 handoff."""

from __future__ import annotations

import argparse
import base64
from contextlib import contextmanager
import fcntl
import importlib.util
import json
import os
from pathlib import Path
import signal

import replay


ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[1]
EXPORTER = ROOT.parent / "identity-event-exporter"
EVIDENCE = ROOT / "evidence"
REPORT = EVIDENCE / "report.json"
INDEX = EVIDENCE / "preflight.json"
LEDGER = EVIDENCE / "ledger.json"
COMPARISON = EVIDENCE / "comparison.json"
ADAPTER = ROOT / "adapter.py"
README = ROOT / "README.md"
STAGING_PROFILE = EXPORTER / "evidence" / "staging-intended.json"
DRAFT_MANIFEST = EXPORTER / "preflight" / "attempt-manifest.draft.json"
VERIFY_PREFLIGHT_PATH = EXPORTER / "preflight" / "verify_preflight.py"


def _load_verify_preflight():
    spec = importlib.util.spec_from_file_location("hx430_verify_preflight", VERIFY_PREFLIGHT_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError("verify-preflight-unavailable")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


preflight = _load_verify_preflight()


REPORT_SCHEMA = "hexalith.identity-sink.review.v1"
# Canonical digest of the ten reviewed Story 4.30 path/digest pairs.
HISTORICAL_PINS_SHA256 = "sha256:7d2a0b6cb6627d9059a7df500fd06431ebe6bbdce5f37ca5fbe40128f75f3cc7"
HANDOFF_SCHEMA = "hexalith.story-433.fixture-handoff.v1"

REFUSALS = {
    "6": "checkpoint-lineage-unproven",
    "7": "durable-inventory-unproven",
}

OFFLINE_ADAPTER_FIELDS = {
    "6": ("headProtocol", "generationLineage"),
    "7": ("provider", "durableCommit"),
}

OPEN_CUSTODY_BINDINGS = (
    "account",
    "bucket",
    "checkpointStoreId",
    "endpoint",
    "kmsKeyRef",
    "prefix",
    "region",
    "retention",
    "sinkStoreId",
)

ROW6_OPEN_FIELDS = ("checkpointStoreId",)

ROW_CLAIMS = {
    "6": {
        "lost-event-and-head-acks": (
            "Lost event ack after commit reconciled via unique ListObjectVersions + exact GetObject(versionId); lost head ack after commit accepted from prior head.json lineage even after a concurrent writer-2 takeover; lost generation/head acks before commit halted fail-closed with 0 duplicate PUTs.",
            "Live S3 network partitions, KMS latency, and real provider timeouts remain open.",
        ),
        "empty-local-state-restart": (
            "Discarding all local publisher/exporter state before generation commit, before head CAS, and after head CAS recovered authoritative head.json and lineage directly from S3 without duplicating cuts.",
            "Process crash recovery against live S3 and real operator runbooks remain open.",
        ),
        "stale-writers": (
            "Epoch-1 stale writer publish, stale-ETag If-Match CAS, and reused writer tokens (writer-1, writer-2) were refused with history intact.",
            "Live IAM role separation and concurrent multi-host fencing remain open.",
        ),
        "wrong-versions": (
            "Wrong VersionId references, mismatched SHA-256 readbacks, non-unique immutable versions, delete markers, and unexplained prefix objects were rejected fail-closed by both publisher and independent read-only observer while holding frontier at the last proven cut.",
            "Live S3 bucket policy, lifecycle/delete prohibitions, and KMS custody remain open.",
        ),
        "fenced-takeover": (
            "Genesis succeeded once via If-None-Match: * on an empty prefix; reinit and missing-head transitions were refused; takeover advanced epoch via If-Match; replaying an older valid head refused regression.",
            "Live multi-principal operational takeover procedures remain open.",
        ),
    },
    "7": {
        "checksum-bound-conditional-create": (
            "Event and generation PUTs sent If-None-Match: *, explicit Base64 x-amz-checksum-sha256, x-amz-storage-class: STANDARD, and SSE-KMS headers with sdkWriteRetries=0; empty and 'null' VersionIds were refused.",
            "Live AWS/Scaleway bucket versioning, real KMS key policy, and real provider receipts remain open.",
        ),
        "exact-version-readback": (
            "Every committed object and head version was verified via GetObject(versionId) and explicit SHA-256 digest while treating ETags strictly as opaque conditional validators.",
            "Independent primary-loss read and KMS decrypt proof remains open.",
        ),
        "version-and-delete-marker-pagination": (
            "ListObjectVersions walked NextKeyMarker and NextVersionIdMarker across multiple pages (max-keys=2), preserved <DeleteMarker> evidence across page boundaries, and refused truncated scans.",
            "Large-bucket production listing scale and live lifecycle rules remain open.",
        ),
        "fenced-head-publication": (
            "Sole head publisher used If-None-Match: * for genesis and If-Match: <observed-etag> for every takeover and checkpoint cut while object-writer and read-only-observer were refused pre-contact and HTTP 403.",
            "Live IAM/bucket policies and cross-account custody separation remain open.",
        ),
        "conditional-conflicts": (
            "412 PreconditionFailed and 409 ConditionalRequestConflict responses (including 412 against a delete marker) reconciled unique matching immutable versions and halted fail-closed on content mismatch or delete-marker conflicts with 0 duplicate PUTs.",
            "Real S3 conditional conflict edge cases under multi-region/high contention remain open.",
        ),
        "uncertain-writes": (
            "Both captures cover a lost event response after commit, generation loss before commit and head loss before and after commit. The separate test_sink.py suite also exercises event loss before commit and generation loss after commit. Verification of the captures alone does not run those tests.",
            "Real TLS/TCP timeout recovery and live observability remain open.",
        ),
    },
}

LIMITS = [
    "Administrator review pending (`ownerReview: pending`). All 12 Story 4.30 technical bindings remain unresolved and freeze remains withheld.",
    "Exercises an isolated loopback Python stdlib S3 HTTP/XML fixture with SQLite backing; no live AWS/Scaleway account, hosted bucket, KMS/OpenBao custody, or vendor SDK in src/ was used.",
    "The 9 live custody bindings (account, bucket, checkpointStoreId, endpoint, kmsKeyRef, prefix, region, retention, sinkStoreId) remain open and are intentionally excluded from row 6-7 covers.",
    "Story 4.14 Stage 1 and Scaleway fr-par remain strictly on HOLD (17 outstanding access checks, replacementApproved=false, downstreamGatesOpen=false).",
    "No live measurement (4.19), ratification (4.9), or staging deployment (4.22) is authorized; runReady=false, ratifiedMaximumMs=null, frozenManifestSha256=null, detached row #13 unset.",
]


def render(obj: object) -> bytes:
    return (json.dumps(obj, sort_keys=True, indent=2, allow_nan=False) + "\n").encode("utf-8")


def _source_digests() -> dict[str, str]:
    files = (
        ROOT / "adapter.py",
        ROOT / "s3_fixture.py",
        ROOT / "harness.py",
        ROOT / "replay.py",
        ROOT / "handoff.py",
        ROOT / "test_sink.py",
        README,
    )
    return {path.relative_to(REPO).as_posix(): replay.digest(path.read_bytes()) for path in files}


def _check_withheld(result: dict, expected_pin_count: int, *, sink_bound: bool) -> None:
    replay.check(
        result["unresolvedCount"] == 12
        and result["runReady"] is False
        and result["pinnedInputsVerified"] == expected_pin_count
        and result["status"] == "WITHHELD_INCOMPLETE_EVIDENCE"
        and result["story414HoldsIntact"] is True
        and result["detachedAuthorizationUnset"] is True
        and result["ratifiedMaximumMs"] is None
        and result["frozenManifestSha256"] is None
        and result["monitorAppointment"]["status"] == "PENDING_ADMINISTRATOR_APPOINTMENT"
        and result["monitorAppointment"]["appointed"] is False
        and result["placementReconciliation"] == {"verified": False, "status": "UNRESOLVED_PLACEMENT_PENDING"}
        and (
            (not any(b == "provider-identity-unbound:sink" for b in result["blockers"]))
            if sink_bound
            else ("provider-identity-unbound:sink" in result["blockers"])
        ),
        "preflight-hold-invariant",
    )


def _offline_bindings(primary: dict, adapter_sha: str) -> dict[str, dict]:
    scope = primary["scope"]
    prefix = scope["prefix"]
    return {
        "6": {
            "checkpointStoreId": "offline-fixture-checkpoint-store-unassigned",
            "headProtocol": (
                "If-None-Match: * genesis once on empty prefix; If-Match: observed-etag CAS for takeover and "
                "checkpoint publication; prior head.json exact-version walk for lost head acks; sdkWriteRetries=0"
            ),
            "generationLineage": (
                "Immutable canonical generation JSON at generations/<sha256>.json binding preparedAt, fence, "
                "predecessor, cut, and exact (key, version, sha256) member references with non-regression"
            ),
        },
        "7": {
            "provider": {
                "id": "offline-s3-sink-adapter-v1",
                "artifactPath": ADAPTER.relative_to(REPO).as_posix(),
                "sha256": adapter_sha,
            },
            "durableCommit": (
                "Single zero-retry conditional PutObject (If-None-Match: * or If-Match: observed-etag) with "
                "x-amz-checksum-sha256, STANDARD storage class, aws:kms SSE-KMS, non-empty non-null VersionId, "
                "opaque ETag validator, exact GetObject(versionId) + SHA-256 readback, and paginated "
                "ListObjectVersions walking NextKeyMarker + NextVersionIdMarker preserving delete markers"
            ),
            # Offline fixture placeholders ONLY; intentionally excluded from `covers` so Story 4.30
            # keeps all 9 live custody bindings explicitly open (`owner-proof-missing:<field>`).
            "sinkStoreId": "offline-fixture-sink-store-unassigned",
            "checkpointStoreId": "offline-fixture-checkpoint-store-unassigned",
            "account": "offline-fixture-account-unassigned",
            "region": "offline-loopback-unassigned",
            "endpoint": "http://127.0.0.1:0-disposable-fixture",
            "bucket": scope["bucket"],
            "prefix": prefix,
            "kmsKeyRef": primary["protocol"]["kmsKeyRef"],
            "retention": "offline-disposable-fixture-only-unassigned",
        },
    }


def review_inputs() -> tuple[dict, dict, dict]:
    raw_primary = LEDGER.read_bytes()
    raw_comparison = COMPARISON.read_bytes()
    primary = replay.parse_strict_json(raw_primary)
    comparison = replay.parse_strict_json(raw_comparison)

    # Replay and cross-check both independent captures
    compared = replay.compare_captures(primary, comparison)

    # Verify adapter disk digest matches both captures
    adapter_sha = replay.digest(ADAPTER.read_bytes())
    replay.check(
        primary["adapter"]["sha256"] == adapter_sha and comparison["adapter"]["sha256"] == adapter_sha,
        "adapter-disk-mismatch",
    )

    # Verify alignment with unchanged Story 4.29 staging-intended.json protocol pins
    staging = replay.parse_strict_json(STAGING_PROFILE.read_bytes())
    replay.check(
        staging["export"]["sdkWriteRetries"] == 0
        and staging["sinkProtocol"]["storageClass"] == "STANDARD"
        and staging["sinkProtocol"]["versioning"] == "Enabled"
        and staging["sinkProtocol"]["eventAndGenerationCreate"] == "If-None-Match: *"
        and staging["runReady"] is False
        and staging["ratifiedMaximumMs"] is None,
        "staging-profile-pin-drift",
    )

    rows = _offline_bindings(primary, adapter_sha)
    report = {
        "schema": REPORT_SCHEMA,
        "story": "4.33",
        "ownerReview": "pending",
        "authorization": None,
        "runReady": False,
        "ratifiedMaximumMs": None,
        "frozenManifestSha256": None,
        "detachedAuthorizationUnset": True,
        "story414": dict(preflight.EXPECTED_STORY_414),
        "stagingProfilePin": {
            "path": STAGING_PROFILE.relative_to(REPO).as_posix(),
            "sha256": replay.digest(STAGING_PROFILE.read_bytes()),
        },
        "adapter": {
            "id": "offline-s3-sink-adapter-v1",
            "path": ADAPTER.relative_to(REPO).as_posix(),
            "sha256": adapter_sha,
        },
        "sources": _source_digests(),
        "captures": [
            {
                "role": "primary",
                "path": LEDGER.relative_to(REPO).as_posix(),
                "sha256": replay.digest(raw_primary),
                "scope": primary["scope"],
                "teardown": primary["teardown"],
            },
            {
                "role": "comparison",
                "path": COMPARISON.relative_to(REPO).as_posix(),
                "sha256": replay.digest(raw_comparison),
                "scope": comparison["scope"],
                "teardown": comparison["teardown"],
            },
        ],
        "comparison": compared,
        "partition": {
            "offlineAdapterFields": {
                "checkpoint-lineage-unproven": list(OFFLINE_ADAPTER_FIELDS["6"]),
                "durable-inventory-unproven": list(OFFLINE_ADAPTER_FIELDS["7"]),
            },
            "coveredClaims": {
                "checkpoint-lineage-unproven": sorted(ROW_CLAIMS["6"]),
                "durable-inventory-unproven": sorted(ROW_CLAIMS["7"]),
            },
            "openCustodyBindings": list(OPEN_CUSTODY_BINDINGS),
        },
        "claims": {
            REFUSALS[num]: {
                claim: {
                    "demonstratedOffline": True,
                    "observed": desc[0],
                    "open": desc[1],
                    "ownerProof": "pending",
                    "staging": "open",
                }
                for claim, desc in claims.items()
            }
            for num, claims in ROW_CLAIMS.items()
        },
        "rows": rows,
        "uncovered": LIMITS,
    }
    return primary, comparison, report


def build_handoff(primary: dict, report: dict) -> dict:
    """Exercise the checked-in Story 4.30 draft in memory only; never mutate disk files."""
    draft = preflight.load_json_file(DRAFT_MANIFEST)
    replay.check(
        replay.canonical_digest(draft["pinnedInputs"]) == HISTORICAL_PINS_SHA256,
        "historical-pins-drift",
    )
    baseline_result = preflight.verify_manifest(draft, repo_root=REPO)
    _check_withheld(baseline_result, 10, sink_bound=False)
    replay.check(len(draft["pinnedInputs"]) == 10, "draft-pin-count")

    scope = {
        "runId": primary["scope"]["runId"],
        "attemptId": primary["scope"]["attemptId"],
    }
    draft.update(scope)

    report_rel = REPORT.relative_to(REPO).as_posix()
    ledger_rel = LEDGER.relative_to(REPO).as_posix()
    comparison_rel = COMPARISON.relative_to(REPO).as_posix()
    adapter_rel = ADAPTER.relative_to(REPO).as_posix()
    pins = {
        report_rel: replay.digest(render(report)),
        ledger_rel: report["captures"][0]["sha256"],
        comparison_rel: report["captures"][1]["sha256"],
        adapter_rel: report["adapter"]["sha256"],
    }
    draft["pinnedInputs"].update(pins)

    rows_out: dict[str, dict] = {}
    for num, raw_binding in replay.parse_strict_json(render(report["rows"])).items():
        refusal = REFUSALS[num]
        (row,) = (r for r in draft["bindings"] if r["refusal"] == refusal)
        binding = dict(raw_binding)
        binding["scope"] = scope
        covers = sorted(list(OFFLINE_ADAPTER_FIELDS[num]) + list(ROW_CLAIMS[num]))
        owner = "Platform exporter owner (offline adapter review pending)" if num == "6" else "Sink service owner (offline adapter review pending)"
        evidence_entry = {
            "path": report_rel,
            "sha256": pins[report_rel],
            "scope": scope,
            "owner": owner,
            "bindingSha256": replay.canonical_digest(binding),
            "covers": covers,
        }
        rows_out[num] = {
            "refusal": refusal,
            "binding": binding,
            "evidence": [evidence_entry],
            "coveredAdapterFields": list(OFFLINE_ADAPTER_FIELDS[num]),
            "coveredClaims": sorted(ROW_CLAIMS[num]),
            "omittedOpenCustodyFields": list(ROW6_OPEN_FIELDS if num == "6" else OPEN_CUSTODY_BINDINGS),
        }
        row.update(owner=owner, binding=binding, evidence=[evidence_entry])

    draft["providerIdentities"]["sink"] = rows_out["7"]["binding"]["provider"]

    result = preflight.verify_manifest(draft, repo_root=REPO)
    _check_withheld(result, 14, sink_bound=True)

    gaps = {item["refusal"]: item["reasons"] for item in result["unresolvedBindings"]}
    expected_row6 = sorted(["missing-offline-owner-evidence"] + [f"owner-proof-missing:{f}" for f in ROW6_OPEN_FIELDS])
    expected_row7 = sorted(["missing-offline-owner-evidence"] + [f"owner-proof-missing:{f}" for f in OPEN_CUSTODY_BINDINGS])
    replay.check(sorted(gaps[REFUSALS["6"]]) == expected_row6, "row6-handoff-partition")
    replay.check(sorted(gaps[REFUSALS["7"]]) == expected_row7, "row7-handoff-partition")

    return {
        "schema": HANDOFF_SCHEMA,
        "story": "4.33",
        "ownerReview": "pending",
        "authorization": None,
        "runReady": False,
        "ratifiedMaximumMs": None,
        "frozenManifestSha256": None,
        "detachedAuthorizationUnset": True,
        "story414HoldsIntact": True,
        "status": result["status"],
        "unresolvedCount": result["unresolvedCount"],
        "pinnedInputsVerified": result["pinnedInputsVerified"],
        "providerIdentitySinkBound": True,
        "pinnedInputs": pins,
        "offlineAdapterFields": {
            REFUSALS["6"]: list(OFFLINE_ADAPTER_FIELDS["6"]),
            REFUSALS["7"]: list(OFFLINE_ADAPTER_FIELDS["7"]),
        },
        "openCustodyBindings": list(OPEN_CUSTODY_BINDINGS),
        "remainingRowGaps": {
            REFUSALS["6"]: gaps[REFUSALS["6"]],
            REFUSALS["7"]: gaps[REFUSALS["7"]],
        },
        "rows": rows_out,
        "uncovered": LIMITS,
    }


def _verify_locked(expected_digest: str) -> dict:
    raw = REPORT.read_bytes()
    replay.check(replay.digest(raw) == expected_digest, "report-digest-mismatch")
    primary, _, report = review_inputs()
    replay.check(raw == render(report), "report-content-drift")
    handoff_doc = build_handoff(primary, report)
    replay.check(INDEX.read_bytes() == render(handoff_doc), "preflight-index-drift")
    return handoff_doc


def _replace(path: Path, data: bytes, directory_fd: int) -> None:
    # All writers hold the evidence directory lock. Keep renames on this filesystem.
    staged = EVIDENCE / ".handoff-stage.tmp"
    try:
        with staged.open("xb") as out:
            out.write(data)
            out.flush()
            os.fsync(out.fileno())
        staged.replace(path)
        os.fsync(directory_fd)
    finally:
        staged.unlink(missing_ok=True)


def _finish(journal: Path, directory_fd: int) -> None:
    journal.unlink()
    os.fsync(directory_fd)


def _recover(journal: Path, directory_fd: int) -> None:
    """Restore both previous byte strings. Leave the journal for retry on any error."""
    if not journal.exists():
        return
    backups = replay.parse_strict_json(journal.read_bytes())
    errors = []
    for path in (INDEX, REPORT):
        try:
            original = backups[path.name]
            if original is None:
                path.unlink(missing_ok=True)
            else:
                _replace(path, base64.b64decode(original, validate=True), directory_fd)
        except Exception as exc:
            errors.append(exc)
    if errors:
        raise ExceptionGroup("handoff-restore-failed", errors)
    os.fsync(directory_fd)
    _finish(journal, directory_fd)


@contextmanager
def _locked_evidence():
    # A process exit releases flock. Recover an unfinished pair before any reader
    # or writer uses it, including after a hard kill between the two renames.
    directory_fd = os.open(EVIDENCE, os.O_DIRECTORY)
    try:
        fcntl.flock(directory_fd, fcntl.LOCK_EX)
        (EVIDENCE / ".handoff-stage.tmp").unlink(missing_ok=True)
        journal = EVIDENCE / ".handoff-rollback.json"
        _recover(journal, directory_fd)
        yield directory_fd, journal
    finally:
        os.close(directory_fd)


def verify(expected_digest: str) -> dict:
    with _locked_evidence():
        return _verify_locked(expected_digest)


def publish() -> str:
    terminated: list[int] = []

    def _defer(signum: int, _frame: object) -> None:
        terminated.append(signum)

    previous: dict[int, object] = {}
    for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        handler = signal.getsignal(sig)
        if handler != signal.SIG_IGN:
            previous[sig] = signal.signal(sig, _defer)
    try:
        with _locked_evidence() as (directory_fd, journal):
            primary, _, report = review_inputs()
            raw_report = render(report)
            expected = replay.digest(raw_report)
            if terminated:
                raise SystemExit(128 + terminated[0])

            backups = {
                path.name: base64.b64encode(path.read_bytes()).decode("ascii") if path.exists() else None
                for path in (REPORT, INDEX)
            }
            _replace(journal, render(backups), directory_fd)
            try:
                # The preflight verifier must hash the new report at its retained path.
                _replace(REPORT, raw_report, directory_fd)
                _replace(INDEX, render(build_handoff(primary, report)), directory_fd)
                _verify_locked(expected)
            except BaseException:
                _recover(journal, directory_fd)
                raise
            _finish(journal, directory_fd)
        if terminated:
            raise SystemExit(128 + terminated[0])
        return expected
    finally:
        for sig, handler in previous.items():
            signal.signal(sig, handler)


def main() -> None:
    parser = argparse.ArgumentParser(allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--expected-digest")
    mode.add_argument("--generate", action="store_true")
    args = parser.parse_args()
    if args.generate:
        print(publish())
    else:
        verify(args.expected_digest)
    print(
        "Validated offline Story 4.33 S3 sink & checkpoint-lineage evidence for rows 6 and 7. "
        "All 9 custody bindings and all 12 Story 4.30 gaps remain open."
    )


if __name__ == "__main__":
    main()
