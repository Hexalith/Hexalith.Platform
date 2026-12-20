"""Strict JSON parser and deterministic offline replay verifier for Story 4.33 captures."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import re

from adapter import (
    CapturedVersionView,
    Refused,
    _valid_version_id,
    encode,
    event_object,
    generation_object,
    head_history,
    identifier,
    namespace,
    raw_digest,
    read_generation,
    reconcile_snapshot,
    sha256_b64,
)


CAPTURE_SCHEMA = "hexalith.identity-sink.capture.v1"
MAX_JSON_DEPTH = 128
SHA256_RE = re.compile(r"sha256:[0-9a-f]{64}")

EXPECTED_MAIN_STEPS = (
    ("missing-head-before-genesis", "refused", "head-missing", -1, 0),
    ("genesis", "proven", None, -1, 0),
    ("reinit-refused", "proven", None, -1, 0),
    ("isolation-and-roles", "proven", None, -1, 0),
    ("takeover-epoch-1", "proven", None, -1, 1),
    ("cut-0-normal", "proven", None, 0, 1),
    ("cut-1-lost-event-ack-and-lost-gen-before-commit", "proven", None, 0, 1),
    ("cut-1-restart-and-lost-head-ack-post-takeover", "proven", None, 1, 2),
    ("stale-writer-and-token-reuse-refused", "proven", None, 1, 2),
    ("cut-2-empty-state-restart-before-head-cas", "proven", None, 2, 2),
    ("cut-3-before-post-cas-restart", "proven", None, 3, 2),
    ("cut-4-after-post-cas-restart", "proven", None, 4, 2),
    ("older-head-replay-refused", "refused", "accepted-head-regressed", 4, 2),
)

EXPECTED_PROBES = (
    ("conflict-409-conditional", "refused", "immutable-content-conflict", 0),
    ("conflict-delete-marker-and-pagination", "refused", "unexplained-object-version", 0),
    ("lost-head-ack-before-commit", "proven", None, 0),
    ("empty-and-null-version-id", "refused", "invalid-version-receipt", -1),
    ("truncated-list-scan", "refused", "inventory-pagination-truncated", 0),
    ("tampered-wrong-version-id", "refused", "exact-version-mismatch", 0),
    ("tampered-sha256-mismatch", "refused", "exact-version-mismatch", 0),
    ("tampered-non-unique-version", "refused", "unexplained-object-version", 0),
    ("tampered-unexplained-extra-object", "refused", "unexplained-object-version", 0),
)


class ReplayRefusal(ValueError):
    """Fail-closed replay refusal for omitted, altered, malformed, or swapped captures."""


def check(condition: bool, reason: str) -> None:
    if not condition:
        raise ReplayRefusal(reason)


def digest(raw: bytes) -> str:
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def canonical_digest(obj: object) -> str:
    return digest(
        json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    )


def valid_prefixed_sha256(value: object) -> bool:
    return isinstance(value, str) and SHA256_RE.fullmatch(value) is not None


def _check_depth_and_values(value: object, depth: int = 0) -> None:
    if depth >= MAX_JSON_DEPTH:
        raise ReplayRefusal("nesting-limit-exceeded")
    if isinstance(value, dict):
        for k, v in value.items():
            check(isinstance(k, str), "malformed-json")
            _check_depth_and_values(v, depth + 1)
    elif isinstance(value, list):
        for item in value:
            _check_depth_and_values(item, depth + 1)
    elif isinstance(value, float):
        check(math.isfinite(value), "non-finite-float")
    else:
        check(value is None or isinstance(value, (str, int, bool)), "malformed-json")


def parse_strict_json(raw: bytes) -> dict:
    """Parse UTF-8 JSON rejecting duplicate keys, non-finite floats, and deep nesting."""
    def _unique_pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
        obj = dict(pairs)
        if len(obj) != len(pairs):
            raise ReplayRefusal("duplicate-json-key")
        return obj

    def _reject_constant(token: str) -> object:
        raise ReplayRefusal("non-finite-float")

    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ReplayRefusal("malformed-json") from exc

    try:
        parsed = json.loads(
            text,
            object_pairs_hook=_unique_pairs,
            parse_constant=_reject_constant,
        )
    except ReplayRefusal:
        raise
    except (ValueError, RecursionError) as exc:
        raise ReplayRefusal("malformed-json") from exc

    _check_depth_and_values(parsed)
    check(isinstance(parsed, dict), "malformed-json")
    return parsed


def load_capture(path: Path) -> dict:
    return parse_strict_json(path.read_bytes())


def _verify_pages(pages: list[dict], inventory: list[dict]) -> None:
    check(isinstance(pages, list) and bool(pages), "pagination-missing")
    # This fixture always fills a two-entry page unless it reaches the end.
    cursor = ("", "")
    offset = 0
    for page in pages:
        end = min(offset + 2, len(inventory))
        check(end > offset, "pagination-invalid")
        last = inventory[end - 1]
        truncated = end < len(inventory)
        following = (last["key"], last["version"]) if truncated else ("", "")
        check(
            (page["keyMarker"], page["versionIdMarker"]) == cursor
            and page["isTruncated"] is truncated
            and type(page["count"]) is int and page["count"] == end - offset
            and (page["nextKeyMarker"], page["nextVersionIdMarker"]) == following,
            "pagination-boundary-mismatch",
        )
        offset, cursor = end, following
    check(offset == len(inventory), "pagination-count-mismatch")


def _verify_opaque_etags(snapshot: dict) -> None:
    for entry, content in zip(snapshot["inventory"], snapshot["exact"], strict=True):
        if entry["deleted"]:
            check(content is None, "delete-marker-has-body")
            continue
        check(isinstance(content, str), "inventory-readback-mismatch")
        body_sha = raw_digest(content.encode("ascii"))
        etag = entry["etag"]
        check(isinstance(etag, str) and bool(etag) and etag.strip('"') != body_sha, "etag-not-opaque")


def _verify_source_cuts(source_cuts: list[dict], source_scope: dict[str, str]) -> None:
    check(isinstance(source_cuts, list) and len(source_cuts) == 5, "source-cuts-incomplete")
    prev_records: dict[str, dict] = {}
    for horizon, item in enumerate(source_cuts):
        check(isinstance(item, dict) and set(item) == {"cut", "records"}, "source-cut-malformed")
        cut = item["cut"]
        records = item["records"]
        check(
            cut["horizon"] == horizon
            and cut["scope"] == source_scope
            and cut["recordsSha256"] == raw_digest(encode(records)),
            "source-cut-digest-mismatch",
        )
        for k, ev in prev_records.items():
            check(records.get(k) == ev, "source-cut-non-monotonic")
        for k, ev in records.items():
            expected_key = raw_digest(encode([ev["instance"], ev["realm"], ev["stream"], ev["native"]]))
            check(k == expected_key and ev["realm"] == source_scope["realm"], "source-record-mismatch")
        prev_records = records


def _replay_step_snapshot(snapshot: dict, source_cuts: list[dict], historical: dict) -> dict:
    try:
        horizon, generation, head_ref, epoch = reconcile_snapshot(snapshot, source_cuts, historical)
    except Refused as exc:
        return {
            "status": "refused",
            "reason": str(exc),
            "horizon": historical["horizon"],
            "epoch": historical["epoch"],
            "head": historical["head"],
            "generation": historical["generation"],
        }
    historical.update(
        {
            "scope": source_cuts[0]["cut"]["scope"],
            "head": head_ref,
            "generation": generation,
            "horizon": horizon,
            "epoch": epoch,
        }
    )
    return {
        "status": "proven",
        "reason": None,
        "horizon": horizon,
        "epoch": epoch,
        "head": head_ref,
        "generation": generation,
    }


def _verify_preparation(step: dict, prior: dict, source_cuts: list[dict]) -> None:
    prepared = step["preparedSnapshot"]
    prefix = step["prefix"]
    check(prepared["prefix"] == prefix, "cross-run-swap")
    _verify_pages(prepared["pages"], prepared["inventory"])
    _verify_opaque_etags(prepared)
    view = CapturedVersionView(prefix, prepared["inventory"], prepared["exact"])
    generation = read_generation(view, prefix, step["preparedGenerationRef"], unique=True)
    published = step["snapshot"]
    # Publication may only prepend one head version and supersede the old latest flag.
    remaining = [
        (dict(entry, isLatest=True) if entry["key"] == prefix + "head.json"
         and entry["version"] == prepared["headVersion"] else entry, body)
        for entry, body in zip(published["inventory"], published["exact"], strict=True)
        if not (entry["key"] == prefix + "head.json" and entry["version"] == published["headVersion"])
    ]
    state = {"scope": None, "head": None, "generation": None, "horizon": -1, "epoch": 0}
    check(
        _replay_step_snapshot(prepared, source_cuts, state) == prior["decision"]
        and remaining == list(zip(prepared["inventory"], prepared["exact"], strict=True))
        and generation["preparedAt"] == prior["decision"]["head"]
        and generation["predecessor"] == step["preparedPredecessor"] == prior["decision"]["generation"]
        and step["preparedGenerationRef"] == step["reconciledGenerationRef"],
        "restart-preparation-invalid",
    )


def _verify_member_fault(probe: dict, cuts: list[dict]) -> None:
    """Reconstruct the one prepared generation from exact, independently observed event versions."""
    snapshot = probe["snapshot"]
    prefix = probe["prefix"]
    view = CapturedVersionView(prefix, snapshot["inventory"], snapshot["exact"])
    base = probe["baselineDecision"]
    check(snapshot["headVersion"] == base["head"]["version"], "probe-head-changed")
    members = {}
    for key, record in cuts[1]["records"].items():
        target = event_object(prefix, key)
        (entry,) = view.inventory(for_key=target)
        event = view.get(target, version=entry["version"])
        check(event is not None and event.body == encode(record), "probe-event-invalid")
        members[key] = event.reference()

    if probe["label"] == "tampered-wrong-version-id":
        for key in cuts[1]["records"].keys() - cuts[0]["records"].keys():
            check(members[key]["version"] != "v999999-wrong", "probe-wrong-version-invalid")
            members[key]["version"] = "v999999-wrong"
    else:
        key = min(cuts[0]["records"])
        original = encode(cuts[0]["records"][key])
        baseline = probe["baselineSnapshot"]["inventory"]
        (target,) = (e for e in baseline if e["key"] == members[key]["key"])
        check(
            target["version"] == members[key]["version"] and probe["corruptGet"] == {
                "key": members[key]["key"],
                "versionId": members[key]["version"],
                "checksumSha256": sha256_b64(original),
                "bodySha256": sha256_b64(original + b" "),
            },
            "probe-wire-checksum-invalid",
        )
        members[key]["sha256"] = "0" * 64

    (prepared,) = (e for e in snapshot["inventory"] if e["key"].startswith(prefix + "generations/")
                   and e["key"] != base["generation"]["key"])
    expected = encode({
        "preparedAt": base["head"],
        "fence": {"epoch": 1, "owner": "probe-writer"},
        "predecessor": base["generation"],
        "cut": cuts[1]["cut"],
        "members": members,
    })
    generation = view.get(prepared["key"], version=prepared["version"])
    check(
        prepared["key"] == generation_object(prefix, expected)
        and generation is not None and generation.body == expected,
        "probe-member-fault-invalid",
    )


def replay_capture(packet: dict) -> dict:
    """Deterministically reproduce every publisher and observer decision in a capture."""
    try:
        return _replay_checked(packet)
    except ReplayRefusal:
        raise
    except (KeyError, IndexError, TypeError, AttributeError, ValueError, Refused) as exc:
        raise ReplayRefusal("malformed-capture") from exc


def _replay_checked(packet: dict) -> dict:
    check(packet.get("schema") == CAPTURE_SCHEMA, "schema-invalid")
    scope = packet["scope"]
    run_id = scope["runId"]
    attempt_id = scope["attemptId"]
    bucket = scope["bucket"]
    prefix = scope["prefix"]
    source_scope = scope["sourceScope"]
    check(
        set(scope) == {"runId", "attemptId", "bucket", "prefix", "sourceScope"}
        and identifier(run_id)
        and identifier(attempt_id)
        and identifier(bucket)
        and prefix == namespace(run_id, attempt_id)
        and set(source_scope) == {"instance", "realm", "epoch", "baseline"}
        and all(identifier(v) for v in source_scope.values())
        and source_scope["realm"] == f"hx419-{run_id}-{attempt_id}",
        "scope-invalid",
    )

    protocol = packet["protocol"]
    check(
        protocol == {
            "service": "offline-s3-http-xml-fixture",
            "storageClass": "STANDARD",
            "sse": "aws:kms",
            "kmsKeyRef": "offline-fixture-kms-key-01",
            "sdkWriteRetries": 0,
            "listMaxKeys": 2,
            "eventAndGenerationCreate": "If-None-Match: *",
            "headCreate": "If-None-Match: *",
            "headTakeoverAndPublication": "If-Match: observed-etag",
        },
        "protocol-mismatch",
    )

    adapter_info = packet["adapter"]
    check(
        adapter_info["path"] == "infrastructure/identity-event-sink/adapter.py"
        and valid_prefixed_sha256(adapter_info["sha256"]),
        "adapter-pin-invalid",
    )

    teardown = packet["teardown"]
    check(
        teardown == {
            "fixtureCount": 10,
            "allClosed": True,
            "survivingSockets": 0,
            "survivingFiles": 0,
            "allTempScoped": True,
        },
        "teardown-unverified",
    )

    source_cuts = packet["sourceCuts"]
    _verify_source_cuts(source_cuts, source_scope)

    # Replay mainLineage
    main_steps = packet["mainLineage"]
    check(isinstance(main_steps, list) and len(main_steps) == len(EXPECTED_MAIN_STEPS), "missing-main-step")
    historical: dict[str, object] = {
        "scope": None,
        "head": None,
        "generation": None,
        "horizon": -1,
        "epoch": 0,
    }
    main_results: list[dict] = []
    seen_versions: set[str] = set()
    cut1_head_ref: dict[str, str] | None = None

    for idx, (step, expected) in enumerate(zip(main_steps, EXPECTED_MAIN_STEPS, strict=True)):
        exp_label, exp_status, exp_reason, exp_horizon, exp_epoch = expected
        check(step["label"] == exp_label and step["prefix"] == prefix, "step-order-or-scope-mismatch")

        if exp_label == "missing-head-before-genesis":
            check(
                step["observed"] == {"historyRefusal": "head-missing", "takeoverRefusal": "head-missing"}
                and step["decision"] == {"status": "refused", "reason": "head-missing", "horizon": -1, "epoch": 0},
                "decision-drift",
            )
            main_results.append(dict(step["decision"], label=exp_label))
            continue

        snap = step["snapshot"]
        check(snap["prefix"] == prefix, "cross-run-swap")
        _verify_pages(snap["pages"], snap["inventory"])
        _verify_opaque_etags(snap)
        for entry in snap["inventory"]:
            seen_versions.add(str(entry["version"]))

        recomputed = _replay_step_snapshot(snap, source_cuts, historical)
        check(canonical_digest(recomputed) == canonical_digest(step["decision"]), "decision-drift")
        check(
            recomputed["status"] == exp_status
            and recomputed["reason"] == exp_reason
            and recomputed["horizon"] == exp_horizon
            and recomputed["epoch"] == exp_epoch,
            "unexpected-decision",
        )

        # Step-specific invariants
        if exp_label == "genesis":
            proof = step["putProof"]
            head_entries = [e for e in snap["inventory"] if e["key"] == prefix + "head.json"]
            check(
                len(head_entries) == 1
                and proof["ifNoneMatch"] == "*"
                and proof["storageClass"] == "STANDARD"
                and proof["sse"] == "aws:kms"
                and proof["etag"] == head_entries[0]["etag"]
                and proof["etagDistinctFromSha256"] is True
                and proof["etag"].strip('"') != recomputed["head"]["sha256"]
                and proof["putCount"] == 1
                and proof["versionId"] == snap["headVersion"],
                "genesis-proof-invalid",
            )
        elif exp_label == "reinit-refused":
            check(step["refusal"] == "cannot-reinitialize-existing-head" and step["putCount"] == 0, "reinit-proof-invalid")
        elif exp_label == "isolation-and-roles":
            check(
                step["preContactSocketsOpened"] == 0
                and step["preContactRefusals"] == {
                    "foreignEndpoint": "foreign-endpoint-refused",
                    "foreignPort": "foreign-endpoint-refused",
                    "foreignBucket": "bucket-out-of-scope",
                    "outOfPrefix": "object-out-of-scope",
                    "writerHead": "immutable-writer-scope",
                    "headEvent": "head-writer-scope",
                    "observerPut": "observer-read-only",
                    "observerHeadPut": "observer-read-only",
                    "observerDelete": "observer-read-only",
                }
                and step["serverHttpStatuses"] == {
                    "outOfPrefixGet": 403,
                    "writerHeadPut": 403,
                    "headEventPut": 403,
                    "observerPut": 403,
                    "observerHeadPut": 403,
                    "observerDelete": 403,
                    "writerDelete": 403,
                    "headDelete": 403,
                },
                "isolation-proof-invalid",
            )
        elif exp_label == "takeover-epoch-1":
            check(step["fence"] == {"epoch": 1, "owner": "writer-1"} and step["putCount"] == 1, "takeover-proof-invalid")
        elif exp_label == "cut-0-normal":
            check(
                step["eventPutHeadersChecked"] is True
                and len(snap["pages"]) >= 2
                and step["generationRef"] == recomputed["generation"]
                and step["headRef"] == recomputed["head"],
                "cut0-proof-invalid",
            )
        elif exp_label == "cut-1-lost-event-ack-and-lost-gen-before-commit":
            view = CapturedVersionView(prefix, snap["inventory"], snap["exact"])
            new_keys = sorted(set(source_cuts[1]["records"]) - set(source_cuts[0]["records"]))
            ev0_key = event_object(prefix, new_keys[0])
            ev0_ref = step["lostEventAck"]["reconciledRef"]
            ev0_ver = view.get(ev0_ref["key"], version=ev0_ref["version"]) if isinstance(ev0_ref, dict) else None
            check(
                step["lostEventAck"]["putCount"] == 1
                and step["lostEventAck"]["key"] == ev0_key
                and isinstance(ev0_ref, dict)
                and ev0_ref["key"] == ev0_key
                and step["lostEventAck"]["fault"] == "drop-after-commit"
                and step["lostEventAck"]["committedVersionId"] == ev0_ref["version"]
                and ev0_ver is not None
                and ev0_ver.reference() == ev0_ref
                and ev0_ver.body == encode(source_cuts[1]["records"][new_keys[0]])
                and step["lostGenBeforeCommit"]["putCount"] == 1
                and step["lostGenBeforeCommit"]["refusal"] == "immutable-write-unresolved",
                "lost-ack-proof-invalid",
            )
            prior_gen0 = read_generation(view, prefix, recomputed["generation"])
            members_cut1 = dict(prior_gen0["members"])
            for k in new_keys:
                ek = event_object(prefix, k)
                matches = [e for e in snap["inventory"] if e["key"] == ek]
                check(len(matches) == 1, "lost-ack-proof-invalid")
                ver = view.get(ek, version=str(matches[0]["version"]))
                check(ver is not None and ver.body == encode(source_cuts[1]["records"][k]), "lost-ack-proof-invalid")
                members_cut1[k] = ver.reference()
            expected_gen1_body = encode(
                {
                    "preparedAt": recomputed["head"],
                    "fence": {"epoch": 1, "owner": "writer-1"},
                    "predecessor": recomputed["generation"],
                    "cut": source_cuts[1]["cut"],
                    "members": members_cut1,
                }
            )
            expected_gen1_key = generation_object(prefix, expected_gen1_body)
            check(
                step["lostGenBeforeCommit"]["key"] == expected_gen1_key
                and all(e["key"] != expected_gen1_key for e in snap["inventory"]),
                "lost-ack-proof-invalid",
            )
        elif exp_label == "cut-1-restart-and-lost-head-ack-post-takeover":
            cut1_head_ref = step["reconciledCut1HeadRef"]
            check(
                step["subsequentTakeoverFence"] == {"epoch": 2, "owner": "writer-2"}
                and step["headPutCountIncludingTakeover"] == 2
                and step["subsequentTakeoverHeadRef"] == recomputed["head"]
                and cut1_head_ref["version"] != recomputed["head"]["version"],
                "post-takeover-proof-invalid",
            )
            # Only the publication immediately before takeover proves the lost receipt.
            view = CapturedVersionView(prefix, snap["inventory"], snap["exact"])
            chain = head_history(view, prefix, view.get(prefix + "head.json", version=snap["headVersion"]))
            check(
                len(chain) >= 2
                and chain[-2][0].reference() == cut1_head_ref
                and chain[-2][1]["fence"] == {"epoch": 1, "owner": "writer-1"}
                and chain[-2][1]["generation"] == recomputed["generation"]
                and chain[-1][1]["fence"] == step["subsequentTakeoverFence"],
                "post-takeover-ancestry-missing",
            )
            check(
                len(chain) >= 3
                and chain[-3][0].reference() == main_steps[idx - 1]["decision"]["head"]
                and step["lostHeadAck"] == {
                    "key": prefix + "head.json",
                    "ifMatch": chain[-3][0].etag,
                    "fault": "drop-after-commit",
                    "status": None,
                    "committedVersionId": cut1_head_ref["version"],
                    "checksumSha256": sha256_b64(chain[-2][0].body),
                },
                "lost-head-drop-invalid",
            )
        elif exp_label == "stale-writer-and-token-reuse-refused":
            previous = main_steps[idx - 1]["snapshot"]
            (current,) = (e for e in previous["inventory"] if e["version"] == previous["headVersion"]
                          and e["key"] == prefix + "head.json")
            genesis_etag = main_steps[1]["putProof"]["etag"]
            check(
                snap == previous and current["etag"] != genesis_etag
                and step["staleCas"] == {
                    "key": current["key"], "ifMatch": genesis_etag,
                    "currentEtag": current["etag"], "status": 412,
                },
                "stale-cas-invalid",
            )
            check(
                step["refusals"] == {
                    "staleWriter": "stale-writer",
                    "staleEtagCas": "conditional-conflict",
                    "reusedToken1": "writer-token-reused",
                    "reusedToken2": "writer-token-reused",
                },
                "stale-writer-proof-invalid",
            )
        elif exp_label == "cut-2-empty-state-restart-before-head-cas":
            check(
                step["reconciledGenerationRef"] == recomputed["generation"]
                and step["headRef"] == recomputed["head"],
                "cut2-proof-invalid",
            )
            _verify_preparation(step, main_steps[idx - 1], source_cuts)
        elif exp_label == "cut-3-before-post-cas-restart":
            check(
                step["generationRef"] == recomputed["generation"]
                and step["headRef"] == recomputed["head"],
                "cut3-proof-invalid",
            )
        elif exp_label == "cut-4-after-post-cas-restart":
            check(
                len(snap["pages"]) >= 6
                and step["paginationPageCount"] == len(snap["pages"])
                and step["generationRef"] == recomputed["generation"]
                and step["headRef"] == recomputed["head"],
                "pagination-depth-invalid",
            )
        elif exp_label == "older-head-replay-refused":
            check(
                cut1_head_ref is not None
                and step["replayedHeadVersion"] == cut1_head_ref["version"]
                and snap["headVersion"] == step["replayedHeadVersion"],
                "older-head-proof-invalid",
            )

        main_results.append(dict(recomputed, label=exp_label))

    # Replay negativeProbes
    probes = packet["negativeProbes"]
    check(isinstance(probes, list) and len(probes) == len(EXPECTED_PROBES), "missing-negative-probe")
    probe_results: list[dict] = []

    for probe, expected in zip(probes, EXPECTED_PROBES, strict=True):
        exp_label, exp_status, exp_reason, exp_horizon = expected
        check(probe["label"] == exp_label and probe["prefix"] == prefix, "probe-order-or-scope-mismatch")

        if exp_label == "conflict-409-conditional":
            k0 = sorted(source_cuts[0]["records"])[0]
            ref = probe["reconciledRef"]
            check(
                probe["matchingStatus"] == 409
                and probe["matchingPutCount"] == 1
                and probe["mismatchStatus"] == 409
                and probe["mismatchPutCount"] == 1
                and probe["mismatchRefusal"] == "immutable-content-conflict"
                and probe["matchingRequest"] == {
                    "key": event_object(prefix, k0), "checksumSha256": sha256_b64(encode(source_cuts[0]["records"][k0])),
                }
                and probe["mismatchRequest"] == {
                    "key": event_object(prefix, k0), "checksumSha256": sha256_b64(encode({"tampered": True})),
                }
                and isinstance(ref, dict)
                and ref.keys() == {"key", "version", "sha256"}
                and ref["key"] == event_object(prefix, k0)
                and _valid_version_id(ref["version"])
                and ref["sha256"] == raw_digest(encode(source_cuts[0]["records"][k0]))
                and probe["decision"] == {"status": "refused", "reason": "immutable-content-conflict", "horizon": 0},
                "probe-409-invalid",
            )
            # Rebuild the accepted cut from the independent observer's inventory
            # and exact readbacks, then match the receipt to that unique event.
            snap = probe["snapshot"]
            check(snap["prefix"] == prefix, "cross-run-swap")
            _verify_pages(snap["pages"], snap["inventory"])
            _verify_opaque_etags(snap)
            state = {"scope": None, "head": None, "generation": None, "horizon": -1, "epoch": 0}
            observed = _replay_step_snapshot(snap, source_cuts, state)
            matches = [e for e in snap["inventory"] if e["key"] == ref["key"]]
            check(
                observed["status"] == "proven" and observed["horizon"] == 0
                and len(matches) == 1 and matches[0]["version"] == ref["version"],
                "probe-409-invalid",
            )
            seen_versions.update(entry["version"] for entry in snap["inventory"])
            probe_results.append(dict(probe["decision"], label=exp_label))
            continue

        if exp_label == "empty-and-null-version-id":
            check(
                probe["receipts"] == [
                    {"key": prefix + "events/empty-vid.json", "versionId": "", "status": 200},
                    {"key": prefix + "events/null-vid.json", "versionId": "null", "status": 200},
                ]
                and all(not _valid_version_id(r["versionId"]) for r in probe["receipts"])
                and probe["emptyVersionRefusal"] == "invalid-version-receipt"
                and probe["nullVersionRefusal"] == "invalid-version-receipt"
                and probe["decision"] == {"status": "refused", "reason": "invalid-version-receipt", "horizon": -1},
                "probe-version-id-invalid",
            )
            probe_results.append(dict(probe["decision"], label=exp_label))
            continue

        # Snapshot-bearing probes: replay baseline (proves horizon 0), then replay tampered/faulted snapshot!
        probe_hist: dict[str, object] = {
            "scope": None,
            "head": None,
            "generation": None,
            "horizon": -1,
            "epoch": 0,
        }
        base_snap = probe["baselineSnapshot"]
        check(base_snap["prefix"] == prefix, "cross-run-swap")
        _verify_pages(base_snap["pages"], base_snap["inventory"])
        _verify_opaque_etags(base_snap)
        for entry in base_snap["inventory"]:
            seen_versions.add(str(entry["version"]))
        base_recomputed = _replay_step_snapshot(base_snap, source_cuts, probe_hist)
        check(
            canonical_digest(base_recomputed) == canonical_digest(probe["baselineDecision"])
            and base_recomputed["status"] == "proven"
            and base_recomputed["horizon"] == 0,
            "probe-baseline-drift",
        )

        if exp_label == "truncated-list-scan":
            page = probe["page"]
            check(
                page == {
                    "prefix": prefix, "maxKeys": 2, "keyMarker": "", "versionIdMarker": "",
                    "isTruncated": True, "nextKeyMarker": "", "nextVersionIdMarker": "",
                    "entries": [{"key": e["key"], "version": e["version"]} for e in base_snap["inventory"][:2]],
                }
                and page["isTruncated"] is True
                and probe["refusal"] == "inventory-pagination-truncated"
                and probe["decision"] == dict(base_recomputed, status="refused", reason=probe["refusal"]),
                "probe-truncation-invalid",
            )
            probe_results.append(dict(probe["decision"], label=exp_label))
            continue

        snap = probe["snapshot"]
        check(snap["prefix"] == prefix, "cross-run-swap")
        _verify_pages(snap["pages"], snap["inventory"])
        _verify_opaque_etags(snap)
        for entry in snap["inventory"]:
            seen_versions.add(str(entry["version"]))
        recomputed = _replay_step_snapshot(snap, source_cuts, probe_hist)
        check(canonical_digest(recomputed) == canonical_digest(probe["decision"]), "probe-decision-drift")
        check(
            recomputed["status"] == exp_status
            and recomputed["reason"] == exp_reason
            and recomputed["horizon"] == exp_horizon,
            "probe-unexpected-decision",
        )

        if exp_label == "conflict-delete-marker-and-pagination":
            dm_by_key = {e["key"]: e["version"] for e in snap["inventory"] if e["deleted"] is True}
            k1 = sorted(set(source_cuts[1]["records"]) - set(source_cuts[0]["records"]))[0]
            ev1_key = event_object(prefix, k1)
            ev1_entries = [e for e in snap["inventory"] if e["key"] == ev1_key]
            marker = {"key": ev1_key, "version": probe["deleteMarkerVersionId"], "etag": "",
                      "deleted": True, "isLatest": True}
            event_body = encode(source_cuts[1]["records"][k1])
            base_head_count = sum(1 for e in base_snap["inventory"] if e["key"] == prefix + "head.json")
            after_head_entries = [e for e in snap["inventory"] if e["key"] == prefix + "head.json"]
            check(
                dm_by_key == {ev1_key: probe["deleteMarkerVersionId"], prefix + "head.json": probe["headDeleteMarkerVersionId"]}
                and len(snap["pages"]) >= 2
                and probe["putConflictStatus"] == 412
                and probe["putCount"] == 1
                and probe["putRefusal"] == "delete-marker-conflict"
                and probe["versionsAfterInjected412"] == 1
                and probe["natural200Status"] == 200
                and probe["natural200PutCount"] == 1
                and probe["natural200Refusal"] == "delete-marker-conflict"
                and probe["inventoryAfterInjected412"] == [marker]
                and len(ev1_entries) == 2
                and ev1_entries[1] == dict(marker, isLatest=False)
                and ev1_entries[0]["deleted"] is False and ev1_entries[0]["isLatest"] is True
                and snap["exact"][snap["inventory"].index(ev1_entries[0])] == event_body.decode("ascii")
                and probe["natural200Receipt"] == {
                    "key": ev1_key, "versionId": ev1_entries[0]["version"], "checksumSha256": sha256_b64(event_body),
                }
                and probe["headIfMatchStatus"] == 412
                and probe["headIfMatchPutCount"] == 1
                and probe["headIfMatchRefusal"] == "conditional-conflict"
                and len(after_head_entries) == base_head_count + 1,
                "probe-delete-marker-invalid",
            )
        elif exp_label == "lost-head-ack-before-commit":
            check(
                probe["headPutCount"] == 1 and probe["headRefusal"] == "head-update-unresolved",
                "probe-lost-head-invalid",
            )
        elif exp_label == "tampered-wrong-version-id":
            _verify_member_fault(probe, source_cuts)
            check(probe["publisherRefusal"] == "exact-version-mismatch", "probe-wrong-version-invalid")
        elif exp_label == "tampered-sha256-mismatch":
            _verify_member_fault(probe, source_cuts)
            check(
                probe["wireReadbackRefusal"] == "readback-checksum-mismatch"
                and probe["publisherRefusal"] == "exact-version-mismatch",
                "probe-sha256-invalid",
            )
        elif exp_label == "tampered-non-unique-version":
            check(probe["publisherRefusal"] == "immutable-version-conflict", "probe-non-unique-invalid")
        elif exp_label == "tampered-unexplained-extra-object":
            check(
                probe["rogueKey"].startswith(prefix)
                and any(e["key"] == probe["rogueKey"] for e in snap["inventory"])
                and probe["publisherRefusal"] == "unexplained-object-version",
                "probe-rogue-key-invalid",
            )

        probe_results.append(dict(recomputed, label=exp_label))

    return {
        "scope": scope,
        "adapter": adapter_info,
        "mainLineage": main_results,
        "negativeProbes": probe_results,
        "versionIds": sorted(seen_versions),
    }


def compare_captures(first: dict, second: dict) -> dict:
    """Replay both captures independently and prove distinct scopes with identical decisions."""
    r1 = replay_capture(first)
    r2 = replay_capture(second)

    check(r1["adapter"] == r2["adapter"], "adapter-drift")
    s1, s2 = r1["scope"], r2["scope"]
    check(
        s1["attemptId"] != s2["attemptId"]
        and s1["prefix"] != s2["prefix"]
        and s1["bucket"] != s2["bucket"]
        and s1["sourceScope"]["epoch"] != s2["sourceScope"]["epoch"]
        and s1["sourceScope"]["baseline"] != s2["sourceScope"]["baseline"]
        and s1["sourceScope"]["realm"] != s2["sourceScope"]["realm"]
        and not (set(r1["versionIds"]) & set(r2["versionIds"])),
        "reused-capture",
    )

    def _signature(res: dict) -> dict:
        return {
            "mainLineage": [
                (item["label"], item["status"], item["reason"], item["horizon"], item["epoch"])
                for item in res["mainLineage"]
            ],
            "negativeProbes": [
                (item["label"], item["status"], item["reason"], item["horizon"])
                for item in res["negativeProbes"]
            ],
        }

    check(_signature(r1) == _signature(r2), "comparison-mismatch")
    return {
        "primary": {
            "attemptId": s1["attemptId"],
            "prefix": s1["prefix"],
            "epoch": s1["sourceScope"]["epoch"],
            "mainSteps": len(r1["mainLineage"]),
            "negativeProbes": len(r1["negativeProbes"]),
        },
        "comparison": {
            "attemptId": s2["attemptId"],
            "prefix": s2["prefix"],
            "epoch": s2["sourceScope"]["epoch"],
            "mainSteps": len(r2["mainLineage"]),
            "negativeProbes": len(r2["negativeProbes"]),
        },
        "decisionsMatch": True,
        "timeline": [
            {
                "label": item["label"],
                "status": item["status"],
                "reason": item["reason"],
                "horizon": item["horizon"],
                "epoch": item["epoch"],
            }
            for item in r1["mainLineage"]
        ],
        "probeTimeline": [
            {
                "label": item["label"],
                "status": item["status"],
                "reason": item["reason"],
                "horizon": item["horizon"],
            }
            for item in r1["negativeProbes"]
        ],
    }


def verify_file(path: Path, expected_digest: str) -> dict:
    raw = path.read_bytes()
    check(digest(raw) == expected_digest, "capture-digest-mismatch")
    return replay_capture(parse_strict_json(raw))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("capture", type=Path)
    parser.add_argument("--expected-digest", required=True)
    args = parser.parse_args()
    result = verify_file(args.capture, args.expected_digest)
    print(
        f"Replayed {result['scope']['attemptId']}: "
        f"{len(result['mainLineage'])} main steps, {len(result['negativeProbes'])} negative probes."
    )
