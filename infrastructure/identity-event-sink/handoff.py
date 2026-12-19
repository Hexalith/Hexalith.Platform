"""Generate and verify Story 4.33 offline sink review report and in-memory Story 4.30 handoff."""

from __future__ import annotations

import argparse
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
RECOVERY = EVIDENCE / ".handoff-recovery.json"
INSTALL = EVIDENCE / ".handoff-install"
LEDGER = EVIDENCE / "ledger.json"
COMPARISON = EVIDENCE / "comparison.json"
ADAPTER = ROOT / "adapter.py"
README = ROOT / "README.md"
STAGING_PROFILE = EXPORTER / "evidence" / "staging-intended.json"
DRAFT_MANIFEST = EXPORTER / "preflight" / "attempt-manifest.draft.json"
APPROVED_DRAFT = "sha256:5d508fdb37139a3d7981b7c5cafc8df68c3e17d4bef0a902d7c88f2bc6427ea1"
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
            "After commit, the writer reconciled a lost event acknowledgement by listing versions and reading the exact version. The publisher recovered the committed head through its history after writer-2 took over. Before commit, lost event, generation and head responses left each operation unresolved. The observer still proved cut 0 in those cases.",
            "Live S3 network partitions, KMS latency, and real provider timeouts remain open.",
        ),
        "empty-local-state-restart": (
            "Fresh exporters received the existing writer identity and fence. They reconstructed progress from head.json and generation history after interruptions before generation commit, before head CAS and after head CAS. No cut was duplicated.",
            "Process crash recovery against live S3 and real operator runbooks remain open.",
        ),
        "stale-writers": (
            "The publisher refused the stale epoch-1 submission and reused writer tokens. The fixture rejected head CAS with a stale ETag. The observer still proved cut 1 at epoch 2.",
            "Live IAM role separation and concurrent multi-host fencing remain open.",
        ),
        "wrong-versions": (
            "Only the object writer received the corrupted GET and rejected its checksum. Separately, the publisher and observer refused a generation with an incorrect member digest. Both also refused wrong VersionIds, duplicate versions, delete markers and unexplained objects, retaining cut 0.",
            "Live S3 bucket policy, lifecycle/delete prohibitions, and KMS custody remain open.",
        ),
        "fenced-takeover": (
            "Genesis succeeded once on an empty prefix. Missing-head transitions and reinitialization were refused. After reinitialization was refused the observer still proved genesis. Conditional takeover advanced the epoch. The observer rejected an older head and retained cut 4.",
            "Live multi-principal operational takeover procedures remain open.",
        ),
    },
    "7": {
        "checksum-bound-conditional-create": (
            "Event and generation PUTs sent If-None-Match: *, explicit Base64 x-amz-checksum-sha256, x-amz-storage-class: STANDARD, and SSE-KMS headers with sdkWriteRetries=0; empty and 'null' VersionIds were refused.",
            "Live AWS/Scaleway bucket versioning, real KMS key policy, and real provider receipts remain open.",
        ),
        "exact-version-readback": (
            "The observer checked inventory versions using exact GetObject(versionId) reads and SHA-256 digests. The adapter used ETags only as conditional validators.",
            "Independent primary-loss read and KMS decrypt proof remains open.",
        ),
        "version-and-delete-marker-pagination": (
            "ListObjectVersions walked NextKeyMarker and NextVersionIdMarker across multiple pages (max-keys=2), preserved <DeleteMarker> evidence across page boundaries, and refused truncated scans.",
            "Large-bucket production listing scale and live lifecycle rules remain open.",
        ),
        "fenced-head-publication": (
            "The head publisher used If-None-Match: * for genesis and If-Match for takeover and publication. The object writer’s head PUT, publisher’s event PUT, observer’s event PUT and observer’s head DELETE were refused before contact and independently with HTTP 403. Genesis remained proven.",
            "Live IAM/bucket policies and cross-account custody separation remain open.",
        ),
        "conditional-conflicts": (
            "The writer reconciled matching 409 and 412 conflicts by exact version. A 409 with mismatched content halted the write while the observer still proved cut 0. On a deleted key, an injected 412 created no version. A separate HTTP 200 stored one live event above the marker, then the adapter refused it on the uniqueness check. Head CAS returned 412. The observer refused the changed inventory and retained cut 0.",
            "Real S3 conditional conflict edge cases under multi-region/high contention remain open.",
        ),
        "uncertain-writes": (
            "Each event, generation and head PUT was interrupted before and after commit without automatic retries. Before commit each outcome remained unresolved at cut 0. After commit the event and generation were reconciled without advancing the head. The committed head was recovered after takeover at cut 1.",
            "Real TLS/TCP timeout recovery and live observability remain open.",
        ),
    },
}

# Replay checks each named case's wire evidence and decision in BOTH captures.
# Keep the mapping here so a new claim cannot earn credit from its description alone.
LOST_WRITES = (
    "lost-event-before-commit", "lost-head-ack-before-commit",
    "cut-1-lost-event-ack-and-lost-gen-before-commit", "cut-1-restart-and-lost-head-ack-post-takeover",
)
CLAIM_CASES = {
    "lost-event-and-head-acks": LOST_WRITES,
    "empty-local-state-restart": (
        "cut-1-restart-and-lost-head-ack-post-takeover", "cut-2-empty-state-restart-before-head-cas",
        "cut-3-before-post-cas-restart", "cut-4-after-post-cas-restart",
    ),
    "stale-writers": ("stale-writer-and-token-reuse-refused",),
    "wrong-versions": (
        "tampered-wrong-version-id", "tampered-sha256-mismatch", "tampered-non-unique-version",
        "tampered-unexplained-extra-object", "conflict-delete-marker-and-pagination",
    ),
    "fenced-takeover": (
        "missing-head-before-genesis", "genesis", "reinit-refused", "takeover-epoch-1", "older-head-replay-refused",
    ),
    "checksum-bound-conditional-create": ("cut-0-normal", "empty-and-null-version-id"),
    "exact-version-readback": ("cut-0-normal", "tampered-sha256-mismatch", "tampered-wrong-version-id"),
    "version-and-delete-marker-pagination": ("conflict-delete-marker-and-pagination", "truncated-list-scan"),
    "fenced-head-publication": ("isolation-and-roles", "genesis", "takeover-epoch-1", "cut-0-normal"),
    "conditional-conflicts": (
        "conflict-409-conditional", "conflict-delete-marker-and-pagination",
        "cut-1-lost-event-ack-and-lost-gen-before-commit",
    ),
    "uncertain-writes": (*LOST_WRITES, "lost-generation-after-commit"),
}


def _check_claims(compared: dict) -> None:
    replay.check(ROW_CLAIMS.keys() == OFFLINE_ADAPTER_FIELDS.keys() == REFUSALS.keys(), "claim-row-drift")
    for num, refusal in REFUSALS.items():
        replay.check(ROW_CLAIMS[num].keys() == preflight.INTEGRATION_CLAIMS[refusal], "claim-set-drift")
        fields = set(preflight.BINDING_FIELDS[refusal]) - set(OPEN_CUSTODY_BINDINGS)
        replay.check(sorted(OFFLINE_ADAPTER_FIELDS[num]) == sorted(fields), "adapter-field-drift")
    expected = set(replay.EXPECTED_MAIN_STEPS) | set(replay.EXPECTED_PROBES)
    observed = {
        (item["label"], item["status"], item["reason"], item["horizon"], item["epoch"])
        for item in compared["timeline"]
    }
    observed.update((item["label"], item["status"], item["reason"], item["horizon"])
                    for item in compared["probeTimeline"])
    proven_cases = {case[0] for case in observed & expected}
    for claims in ROW_CLAIMS.values():
        for claim in claims:
            cases = CLAIM_CASES.get(claim)
            replay.check(cases and proven_cases.issuperset(cases), "claim-evidence-missing")


LIMITS = [
    "A proven timeline entry records the last checkpoint the observer could verify. A refused or unresolved write can leave that checkpoint unchanged.",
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
        VERIFY_PREFLIGHT_PATH,
        DRAFT_MANIFEST,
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
            (not any(b.startswith("provider-identity-") and b.endswith(":sink") for b in result["blockers"]))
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
    _check_claims(compared)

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
    raw = DRAFT_MANIFEST.read_bytes()
    replay.check(replay.digest(raw) == APPROVED_DRAFT == report["sources"][DRAFT_MANIFEST.relative_to(REPO).as_posix()],
                 "historical-draft-drift")
    draft = preflight.load_json_bytes(raw, DRAFT_MANIFEST.name)
    replay.check(draft["runId"] is None and draft["attemptId"] is None and draft["providerIdentities"]["sink"] is None,
                 "draft-already-scoped")
    for row in draft["bindings"]:
        if row["refusal"] in REFUSALS.values():
            replay.check(all(row[key] is None for key in ("owner", "binding", "evidence")), "draft-row-assigned")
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
    historical = draft["pinnedInputs"]
    replay.check(len(pins) == 4 and historical.keys().isdisjoint(pins), "handoff-pin-overlap")
    draft["pinnedInputs"] = historical | pins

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

    provider = rows_out["7"]["binding"]["provider"]
    draft["providerIdentities"]["sink"] = dict(provider)

    result = preflight.verify_manifest(draft, repo_root=REPO)
    _check_withheld(result, 14, sink_bound=True)
    replay.check(draft["providerIdentities"]["sink"] == provider == {
        "id": report["adapter"]["id"], "artifactPath": adapter_rel, "sha256": pins[adapter_rel],
    }, "sink-provider-drift")
    replay.check(draft["pinnedInputs"] == historical | pins, "handoff-pin-drift")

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
        "pinnedInputs": draft["pinnedInputs"],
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


@contextmanager
def _evidence_lock(mode: int):
    # All cooperating readers and writers lock the same stable directory inode.
    fd = os.open(EVIDENCE, os.O_DIRECTORY)
    try:
        fcntl.flock(fd, mode)
        yield
    finally:
        os.close(fd)


def verify(expected_digest: str) -> dict:
    with _evidence_lock(fcntl.LOCK_SH):
        replay.check(not RECOVERY.exists(), "publication-recovery-required")
        return _verify_unlocked(expected_digest)


def _verify_unlocked(expected_digest: str) -> dict:
    raw = REPORT.read_bytes()
    replay.check(replay.digest(raw) == expected_digest, "report-digest-mismatch")
    primary, _, report = review_inputs()
    retained = replay.parse_strict_json(raw)
    replay.check(retained.get("captures") == report["captures"], "capture-digest-mismatch")
    replay.check(raw == render(report), "report-content-drift")
    handoff_doc = build_handoff(primary, report)
    replay.check(INDEX.read_bytes() == render(handoff_doc), "preflight-index-drift")
    return handoff_doc


def _install(path: Path, data: bytes) -> None:
    # A single named transaction slot keeps every rename on the destination filesystem.
    # An interrupted write here has never replaced its destination.
    INSTALL.unlink(missing_ok=True)
    with INSTALL.open("xb") as out:
        out.write(data)
        out.flush()
        os.fsync(out.fileno())
    INSTALL.replace(path)


def _sync_dir(directory: Path) -> None:
    fd = os.open(directory, os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _restore(paths: list[Path]) -> None:
    # Keep the entire prior pair until every restore has succeeded and been synced.
    saved = replay.parse_strict_json(RECOVERY.read_bytes())
    replay.check(saved.keys() == {REPORT.name, INDEX.name}, "invalid-publication-recovery")
    failures = []
    for path in reversed(paths):
        try:
            old = saved[path.name]
            if old is None:
                path.unlink(missing_ok=True)
            else:
                data = bytes.fromhex(old)
                if not path.exists() or path.read_bytes() != data:
                    _install(path, data)
        except Exception as exc:
            failures.append(exc)
    try:
        _sync_dir(EVIDENCE)
    except OSError as exc:
        failures.append(exc)
    if failures:
        raise ExceptionGroup("publication recovery incomplete", failures)
    RECOVERY.unlink()
    _sync_dir(EVIDENCE)


def _publish_locked(terminated: list[int]) -> str:
    def check_cancelled() -> None:
        if terminated:
            raise SystemExit(128 + terminated[0])

    INSTALL.unlink(missing_ok=True)
    if RECOVERY.exists():
        _restore([REPORT, INDEX])
    check_cancelled()
    primary, _, report = review_inputs()
    raw_report = render(report)
    expected = replay.digest(raw_report)
    check_cancelled()

    # Persist exact prior bytes (including absence) before changing either path.
    saved = {path.name: path.read_bytes().hex() if path.exists() else None for path in (REPORT, INDEX)}
    _install(RECOVERY, render(saved))
    replaced = []
    try:
        _sync_dir(EVIDENCE)
        check_cancelled()
        _install(REPORT, raw_report)
        replaced.append(REPORT)
        _sync_dir(EVIDENCE)
        check_cancelled()
        # Story 4.30 hashes the installed report at its canonical path.
        raw_index = render(build_handoff(primary, report))
        check_cancelled()
        _install(INDEX, raw_index)
        replaced.append(INDEX)
        _sync_dir(EVIDENCE)
        _verify_unlocked(expected)
        check_cancelled()
        # Commit the verified index by clearing the pending recovery record.
        RECOVERY.unlink()
    except BaseException as original:
        try:
            _restore(replaced)
        except Exception as recovery:
            raise BaseExceptionGroup("publication and recovery failed", [original, recovery]) from None
        raise
    _sync_dir(EVIDENCE)
    return expected


def publish(*, announce: bool = False) -> str:
    terminated: list[int] = []

    def _defer(signum: int, _frame: object) -> None:
        terminated.append(signum)

    previous: dict[int, object] = {}
    for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        handler = signal.getsignal(sig)
        if handler != signal.SIG_IGN:
            previous[sig] = signal.signal(sig, _defer)
    try:
        with _evidence_lock(fcntl.LOCK_EX):
            try:
                digest = _publish_locked(terminated)
                if announce:
                    # Report the committed digest before restoring default signal handling.
                    print(digest, flush=True)
                return digest
            finally:
                INSTALL.unlink(missing_ok=True)
    finally:
        for sig, handler in previous.items():
            signal.signal(sig, handler)


def main() -> None:
    parser = argparse.ArgumentParser(allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--expected-digest", action="append")
    mode.add_argument("--generate", action="store_true")
    args = parser.parse_args()
    if args.generate:
        publish(announce=True)
    else:
        if len(args.expected_digest) != 1:
            parser.error("supply --expected-digest exactly once")
        verify(args.expected_digest[0])
    print(
        "Validated offline Story 4.33 S3 sink & checkpoint-lineage evidence for rows 6 and 7. "
        "All 9 custody bindings and all 12 Story 4.30 gaps remain open."
    )


if __name__ == "__main__":
    main()
