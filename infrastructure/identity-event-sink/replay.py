"""Strict JSON parser and deterministic offline replay verifier for Story 4.33 captures."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

from adapter import (
    CapturedVersionView,
    Refused,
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


CAPTURE_SCHEMA = "hexalith.identity-sink.capture.v3"
MAX_JSON_DEPTH = 128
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
    ("lost-event-before-commit", "proven", None, 0),
    ("lost-generation-after-commit", "proven", None, 0),
)


class ReplayRefusal(ValueError):
    """Fail-closed replay refusal for omitted, altered, malformed, or swapped captures."""


def check(condition: bool, reason: str) -> None:
    if not condition:
        raise ReplayRefusal(reason)


def digest(raw: bytes) -> str:
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def producer_digests() -> dict[str, str]:
    return {
        "harnessSha256": digest(Path(__file__).with_name("harness.py").read_bytes()),
        "fixtureSha256": digest(Path(__file__).with_name("s3_fixture.py").read_bytes()),
    }


def canonical_digest(obj: object) -> str:
    return digest(
        json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    )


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


def _fields(obj: dict, names: str) -> None:
    check(isinstance(obj, dict) and obj.keys() == set(names.split()), "capture-fields-invalid")


def _same(actual, expected, reason: str) -> None:
    # JSON equality must distinguish zero from false, and integers from floats.
    check(encode(actual) == encode(expected), reason)


def _verify_pages(pages: list[dict], inventory: list[dict]) -> None:
    expected = []
    key = version = ""
    for start in range(0, len(inventory), 2):
        rows = inventory[start:start + 2]
        more = start + len(rows) < len(inventory)
        next_key = rows[-1]["key"] if more else ""
        next_version = rows[-1]["version"] if more else ""
        expected.append({
            "keyMarker": key, "versionIdMarker": version, "isTruncated": more,
            "nextKeyMarker": next_key, "nextVersionIdMarker": next_version, "count": len(rows),
        })
        key, version = next_key, next_version
    check(bool(expected), "pagination-missing")
    _same(pages, expected, "pagination-inventory-mismatch")


def _readback(version) -> dict:
    return {"requestedVersionId": version.version, "versionId": version.version,
            "bodySha256": raw_digest(version.body)}


def _snapshot(snap: dict, scope: dict, previous: dict, *, rollback=False, headless=False) -> dict:
    """Check all rows before reconciliation can stop at an expected refusal."""
    _fields(snap, "bucket prefix inventory exact headVersion pages writes readbacks")
    prefix = scope["prefix"]
    check(snap["prefix"] == prefix and snap["bucket"] == scope["bucket"], "cross-run-swap")
    rows = snap["inventory"]
    _verify_pages(snap["pages"], rows)
    view = CapturedVersionView(prefix, rows, snap["exact"])
    versions = {}
    readbacks = []
    last_key = ""
    latest_head = None
    for row in rows:
        _fields(row, "key version etag deleted isLatest")
        key, vid = row["key"], row["version"]
        check(key >= last_key and row["isLatest"] is (key != last_key), "inventory-order-invalid")
        last_key = key
        check(vid not in versions, "duplicate-version-id")
        version = view.get(key, version=vid)
        versions[vid] = version
        if key == prefix + "head.json" and row["isLatest"]:
            latest_head = vid
        if version.body is not None:
            parsed = parse_strict_json(version.body)
            check(encode(parsed) == version.body, "noncanonical-body")
            check(version.etag.strip('"') != raw_digest(version.body), "etag-not-opaque")
            readbacks.append(_readback(version))
    _same(snap["readbacks"], readbacks, "exact-readback-drift")
    heads = [v for v in versions.values() if v.key == prefix + "head.json" and v.body is not None]
    for i, head in enumerate(heads):
        predecessor = heads[i + 1].reference() if i + 1 < len(heads) else None
        check(parse_strict_json(head.body)["previousHead"] == predecessor, "head-order-invalid")
    check((latest_head is None) == headless and (rollback or snap["headVersion"] == latest_head), "head-selection-invalid")
    check([v for vid, v in versions.items() if vid in previous] == list(previous.values()),
          "immutable-version-drift")
    return versions


def _verify_source_cuts(source_cuts: list[dict], source_scope: dict[str, str]) -> None:
    check(isinstance(source_cuts, list) and len(source_cuts) == 5, "source-cuts-incomplete")
    prior = {}
    for horizon, item in enumerate(source_cuts):
        _fields(item, "cut records")
        records = item["records"]
        check(isinstance(records, dict) and len(records) == len(prior) + 2, "source-count-invalid")
        _same({k: records[k] for k in prior}, prior, "source-cut-non-monotonic")
        ranges = {}
        for offset, (stream, tag, kinds, resource) in enumerate((
            ("admin", "adm", ("GROUP_MEMBERSHIP_DELETE", "GROUP_MEMBERSHIP_CREATE"), "group-ordinary"),
            ("user", "usr", ("LOGIN", "LOGOUT"), "session-01"),
        )):
            native = f"{tag}-{horizon:02d}"
            ts = 100 + 10 * horizon + offset
            instance, realm = source_scope["instance"], source_scope["realm"]
            key = raw_digest(encode([instance, realm, stream, native]))
            _same(records[key], {
                "instance": instance, "realm": realm, "stream": stream, "native": native,
                "actor": "synthetic-actor", "subject": "subject-01", "generation": horizon,
                "effectMs": ts, "timestamp": ts, "operation": "op-" + native,
                "resource": resource, "kind": kinds[horizon % 2],
            }, "source-record-mismatch")
            ranges[stream] = {"count": horizon + 1, "first": [100 + offset, tag + "-00"], "last": [ts, native]}
        _same(item["cut"], {
            "horizon": horizon, "scope": source_scope, "recordsSha256": raw_digest(encode(records)),
            "ranges": ranges,
        }, "source-cut-digest-mismatch")
        prior = records


def _put(scope, key, body, *, stored=None, match=None, status=200, fault=None,
         listed=None, read=True, bad_receipt=None):
    """Expected sanitized wire record from the independently observed version."""
    head = key == scope["prefix"] + "head.json"
    success = status == 200 and stored is not None
    proof = {
        "bucket": scope["bucket"], "key": key, "role": "head-publisher" if head else "object-writer",
        "ifNoneMatch": "*" if match is None else None, "ifMatch": match,
        "checksumSha256": sha256_b64(body), "storageClass": "STANDARD",
        "sse": "aws:kms", "kmsKeyRef": "offline-fixture-kms-key-01",
        "status": status, "fault": fault, "versionId": bad_receipt if bad_receipt is not None else (stored.version if success else None),
        "etag": stored.etag if success else None,
        "committedVersionId": stored.version if fault == "drop-after-commit" else None,
    }
    if listed is not None:
        proof["listed"] = listed
    if stored is not None and read:
        proof["read"] = _readback(stored)
    return proof


def _head_recovery(write, versions):
    heads = [v for v in versions.values() if v.key == write["key"]]
    reads = [_readback(v) for v in heads]
    reads[0]["requestedVersionId"] = None  # Start at the current head, then walk exact predecessors.
    write.pop("read", None)
    write.update(listed=len(heads), historyReads=reads)


def _stored_put(scope, v, *, conflict=False, drop=False, match=None):
    head = v.key == scope["prefix"] + "head.json"
    return _put(scope, v.key, v.body, stored=v, match=match,
                status=None if drop else (412 if conflict else 200),
                fault="drop-after-commit" if drop else None,
                listed=None if head else 1)


def _new_versions(versions, previous):
    return [v for vid, v in versions.items() if vid not in previous]


def _publication_writes(scope, versions, previous, cuts, horizon, *, restart=False, takeover=False):
    """Expected exporter pass, including scoped reconciliation of existing members."""
    prefix = scope["prefix"]
    objects = {v.key: v for v in versions.values()}
    writes = []
    for k in sorted(cuts[horizon]["records"]):
        v = objects[event_object(prefix, k)]
        writes.append(_stored_put(scope, v, conflict=v.version in previous))
    added = _new_versions(versions, previous)
    generation, = [v for v in added if v.key.startswith(prefix + "generations/")]
    writes.append(_stored_put(scope, generation))
    if restart:
        # The second exporter must reuse every already prepared immutable version.
        for write in list(writes):
            writes.append(_stored_put(scope, objects[write["key"]], conflict=True))
    heads = [v for v in added if v.key == prefix + "head.json"]
    check(len(heads) == (2 if takeover else 1), "publication-count-invalid")
    # The takeover callback completes before the interrupted PUT logs its socket drop.
    for i, head in enumerate(heads):
        predecessor = parse_strict_json(head.body)["previousHead"]
        writes.append(_stored_put(scope, head, match=versions[predecessor["version"]].etag,
                                  drop=takeover and i == 1))
    if takeover:
        _head_recovery(writes[-1], versions)
    return writes


def _check_writes(snap, expected, versions, previous, *, injected=()):
    _same(snap["writes"], expected, "wire-proof-invalid")
    committed = [w["committedVersionId"] or w["versionId"] for w in expected
                 if w["status"] == 200 or w["committedVersionId"]]
    _same(sorted(committed + list(injected)), sorted(set(versions) - set(previous)), "inventory-delta-invalid")


def _baseline(probe, scope, cuts):
    base = probe["baselineSnapshot"]
    versions = _snapshot(base, scope, {})
    history = {"scope": None, "head": None, "generation": None, "horizon": -1, "epoch": 0}
    decision = _replay_step_snapshot(base, cuts, history)
    _same(probe["baselineDecision"], decision, "probe-baseline-drift")
    check(decision["status"] == "proven" and decision["horizon"] == 0 and decision["epoch"] == 1,
          "probe-baseline-drift")
    heads = [v for v in versions.values() if v.key == scope["prefix"] + "head.json"]
    published, takeover, genesis = heads
    check(parse_strict_json(published.body)["fence"]["owner"] == "probe-writer", "probe-fence-invalid")
    seed = {v.version: v for v in (genesis, takeover)}
    writes = [_stored_put(scope, genesis), _stored_put(scope, takeover, match=genesis.etag)]
    writes.extend(_publication_writes(scope, versions, seed, cuts, 0))
    _check_writes(base, writes, versions, {})
    return versions, history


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


def _prepared_probe(probe, scope, cuts, base, versions):
    """Reconstruct exactly the prepared successor and the one intended defect."""
    label = probe["label"]
    prefix = scope["prefix"]
    by_key = {v.key: v for v in base.values()}
    added = _new_versions(versions, base)
    anchor = base[probe["baselineSnapshot"]["headVersion"]]
    head = parse_strict_json(anchor.body)
    new_keys = sorted(set(cuts[1]["records"]) - set(cuts[0]["records"]))
    manual = label in ("tampered-wrong-version-id", "tampered-sha256-mismatch", "lost-generation-after-commit")
    writes, injected, extras = [], [], {}
    members = {}
    for key, event in sorted(cuts[1]["records"].items()):
        path = event_object(prefix, key)
        if key in new_keys:
            version, = [v for v in added if v.key == path]
            check(version.body == encode(event), "prepared-event-invalid")
            writes.append(_stored_put(scope, version))
        else:
            version = by_key[path]
            if not manual:
                writes.append(_stored_put(scope, version, conflict=True))
        members[key] = version.reference()

    first = min(cuts[0]["records"])
    original = by_key[event_object(prefix, first)]
    if label == "tampered-wrong-version-id":
        check("v999999-wrong" not in versions, "wrong-version-present")
        for key in new_keys:
            members[key]["version"] = "v999999-wrong"
        extras["publisherRefusal"] = "exact-version-mismatch"
    elif label == "tampered-sha256-mismatch":
        members[first]["sha256"] = "0" * 64
        extras.update(
            corruptRead={**_readback(original), "bodySha256": raw_digest(original.body + b" "),
                         "fault": "corrupt-readback-body"},
            wireReadbackRefusal="readback-checksum-mismatch", publisherRefusal="exact-version-mismatch",
        )

    body = encode({"preparedAt": anchor.reference(), "fence": head["fence"],
                   "predecessor": head["generation"], "cut": cuts[1]["cut"], "members": members})
    generation, = [v for v in added if v.key == generation_object(prefix, body)]
    check(generation.body == body, "probe-generation-invalid")
    lost = label == "lost-generation-after-commit"
    writes.append(_stored_put(scope, generation, drop=lost))
    if lost:
        extras["reconciledRef"] = generation.reference()
    else:
        extras["attempted"] = {"fence": head["fence"], "predecessor": head["generation"],
                               "generation": generation.reference()}

    if label == "lost-head-ack-before-commit":
        candidate = encode({**head, "previousHead": anchor.reference(), "revision": head["revision"] + 1,
                            "generation": generation.reference()})
        writes.append(_put(scope, anchor.key, candidate, match=anchor.etag, status=None,
                           fault="drop-before-commit"))
        _head_recovery(writes[-1], versions)
        extras.update(headPutCount=1, headRefusal="head-update-unresolved")
    elif label == "tampered-non-unique-version":
        duplicate, = [v for v in added if v.key == original.key]
        check(duplicate.body == original.body, "probe-non-unique-invalid")
        injected.append(duplicate.version)
        extras["publisherRefusal"] = "immutable-version-conflict"
    elif label == "tampered-unexplained-extra-object":
        rogue, = [v for v in added if v.key == prefix + "extra/rogue.json"]
        check(rogue.body == encode({"rogue": True}) and rogue.key == probe["rogueKey"], "probe-rogue-key-invalid")
        injected.append(rogue.version)
        extras.update(rogueKey=rogue.key, publisherRefusal="unexplained-object-version")
    elif label == "conflict-delete-marker-and-pagination":
        path = prefix + "events/marker.json"
        live, marker = [v for v in added if v.key == path]
        head_marker, = [v for v in added if v.key == anchor.key]
        check(marker.body is None and head_marker.body is None
              and live.body == encode(cuts[1]["records"][new_keys[0]])
              and probe["snapshot"]["headVersion"] == head_marker.version, "probe-delete-marker-invalid")
        injected.extend([marker.version, head_marker.version])
        writes.extend([
            _put(scope, path, live.body, status=412, fault="conflict-412", listed=1),
            _put(scope, path, live.body, stored=live, listed=2, read=False),
            _put(scope, anchor.key, encode({"afterDm": True}), match=anchor.etag, status=412),
        ])
        extras.update(
            deleteMarkerVersionId=marker.version, headDeleteMarkerVersionId=head_marker.version,
            putConflictStatus=412, putCount=1, putRefusal="delete-marker-conflict", versionsAfterInjected412=1,
            natural200Status=200, natural200PutCount=1, natural200Refusal="delete-marker-conflict",
            headIfMatchStatus=412, headIfMatchPutCount=1, headIfMatchRefusal="conditional-conflict",
            publisherRefusal="delete-marker-conflict",
        )
    _check_writes(probe["snapshot"], writes, versions, base, injected=injected)
    return extras


def _replay_probe(probe, scope, cuts, expected, seen_versions):
    label, status, reason, horizon = expected
    prefix = scope["prefix"]
    check(probe["label"] == label and probe["prefix"] == prefix, "probe-order-or-scope-mismatch")
    headless = label == "empty-and-null-version-id"
    base = {}
    history = {"scope": None, "head": None, "generation": None, "horizon": -1, "epoch": 0}
    fields = "label prefix decision"
    if not headless:
        base, history = _baseline(probe, scope, cuts)
        fields += " baselineSnapshot baselineDecision"
    if label == "truncated-list-scan":
        _fields(probe, fields + " page refusal")
        _same(probe["page"], {
            "bucket": scope["bucket"], "prefix": prefix, "role": "read-only-observer", "status": 200,
            "maxKeys": 2, "keyMarker": "", "versionIdMarker": "", "isTruncated": True,
            "nextKeyMarker": "", "nextVersionIdMarker": "", "returned": 2, "fault": "truncate-list",
        }, "probe-truncation-invalid")
        check(probe["refusal"] == reason, "probe-truncation-invalid")
        versions = base
        result = {"status": status, "reason": reason, "horizon": history["horizon"]}
    else:
        snap = probe["snapshot"]
        versions = _snapshot(snap, scope, base, headless=headless)
        result = _replay_step_snapshot(snap, cuts, history)
        if headless or label == "conflict-409-conditional":
            _same(probe["observerDecision"], result, "probe-observation-drift")
            check(result["horizon"] == horizon and result["status"] == ("refused" if headless else "proven"),
                  "probe-observation-drift")
            result = {"status": status, "reason": reason, "horizon": horizon}
            fields += " observerDecision"

        if headless:
            writes = []
            for i, (name, invalid) in enumerate((("empty", ""), ("null", "null")), 1):
                key = prefix + f"events/{name}-vid.json"
                stored, = [v for v in versions.values() if v.key == key]
                check(stored.body == encode({"a": i}), "probe-version-id-invalid")
                writes.append(_put(scope, key, stored.body, stored=stored, read=False,
                                   fault="bad-version-id", bad_receipt=invalid))
            _same(snap["writes"], writes, "probe-version-id-invalid")
            check(len(versions) == 2, "probe-version-id-invalid")
            extras = {"emptyVersionRefusal": reason, "nullVersionRefusal": reason}
        elif label == "conflict-409-conditional":
            path = event_object(prefix, min(cuts[0]["records"]))
            stored, = [v for v in base.values() if v.key == path]
            _same(probe["reconciledRef"], stored.reference(), "probe-409-invalid")
            writes = [_put(scope, path, body, stored=stored, status=409, fault="conflict-409", listed=1)
                      for body in (stored.body, encode({"tampered": True}))]
            _check_writes(snap, writes, versions, base)
            extras = dict(matchingStatus=409, matchingPutCount=1, mismatchStatus=409, mismatchPutCount=1,
                          mismatchRefusal=reason, reconciledRef=stored.reference())
        elif label == "lost-event-before-commit":
            key = min(set(cuts[1]["records"]) - set(cuts[0]["records"]))
            write = _put(scope, event_object(prefix, key), encode(cuts[1]["records"][key]),
                         status=None, fault="drop-before-commit", listed=0)
            _check_writes(snap, [write], versions, base)
            extras = {"eventRefusal": "immutable-write-unresolved"}
        else:
            extras = _prepared_probe(probe, scope, cuts, base, versions)
        _fields(probe, fields + " snapshot " + " ".join(extras))
        _same({k: probe[k] for k in extras}, extras, "probe-proof-invalid")

    check(not seen_versions.intersection(versions), "reused-probe-fixture")
    seen_versions.update(versions)
    _same(probe["decision"], result, "probe-decision-drift")
    check((result["status"], result["reason"], result["horizon"]) == (status, reason, horizon),
          "probe-unexpected-decision")
    return dict(result, label=label)


def replay_capture(packet: dict) -> dict:
    """Deterministically reproduce every publisher and observer decision in a capture."""
    try:
        return _replay_checked(packet)
    except ReplayRefusal:
        raise
    except (KeyError, IndexError, TypeError, AttributeError, ValueError, RecursionError, Refused, StopIteration) as exc:
        raise ReplayRefusal("malformed-capture") from exc


def _replay_checked(packet: dict) -> dict:
    check(packet.get("schema") == CAPTURE_SCHEMA, "schema-invalid")
    _fields(packet, "schema scope protocol adapter producer sourceCuts mainLineage negativeProbes teardown")
    _same(packet["producer"], producer_digests(), "capture-producer-drift")
    scope = packet["scope"]
    _fields(scope, "runId attemptId bucket prefix sourceScope")
    run_id = scope["runId"]
    attempt_id = scope["attemptId"]
    bucket = scope["bucket"]
    prefix = scope["prefix"]
    source_scope = scope["sourceScope"]
    check(
        identifier(run_id)
        and identifier(attempt_id)
        and identifier(bucket)
        and prefix == namespace(run_id, attempt_id)
        and set(source_scope) == {"instance", "realm", "epoch", "baseline"}
        and all(identifier(v) for v in source_scope.values())
        and source_scope["instance"] == f"offline-source-{attempt_id}"
        and source_scope["realm"] == f"hx419-{run_id}-{attempt_id}",
        "scope-invalid",
    )

    protocol = packet["protocol"]
    _same(
        protocol, {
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
    _fields(adapter_info, "path sha256")
    check(
        adapter_info["path"] == "infrastructure/identity-event-sink/adapter.py"
        and adapter_info["sha256"] == digest(Path(__file__).with_name("adapter.py").read_bytes()),
        "adapter-pin-invalid",
    )

    teardown = packet["teardown"]
    _same(
        teardown, {
            "fixtureCount": 1 + len(EXPECTED_PROBES),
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

    previous = {}
    step_fields = (
        "observed headReadStatuses", "putProof", "refusal putCount", "preContactSocketsOpened preContactRefusals serverHttpStatuses",
        "fence putCount", "eventPutHeadersChecked generationRef headRef", "lostEventAck lostGenBeforeCommit",
        "reconciledCut1HeadRef subsequentTakeoverFence subsequentTakeoverHeadRef headPutCountIncludingTakeover",
        "refusals submittedFence reusedOwners", "preparedPredecessorRef preparedGenerationRef reconciledGenerationRef headRef",
        "generationRef headRef", "generationRef headRef paginationPageCount", "replayedHeadVersion",
    )
    for step, expected, fields in zip(main_steps, EXPECTED_MAIN_STEPS, step_fields, strict=True):
        exp_label, exp_status, exp_reason, exp_horizon, exp_epoch = expected
        check(step["label"] == exp_label and step["prefix"] == prefix, "step-order-or-scope-mismatch")

        missing = exp_label == "missing-head-before-genesis"
        _fields(step, "label kind prefix decision " + fields + ("" if missing else " snapshot"))
        check(step["kind"] == ("refusal" if missing else "observation"), "step-kind-invalid")
        if missing:
            _same(step["headReadStatuses"], [404, 404], "missing-head-read-invalid")
            _fields(step["decision"], "status reason horizon epoch")
            check(type(step["decision"]["epoch"]) is int and type(step["decision"]["horizon"]) is int, "decision-drift")
            check(
                step["observed"] == {"historyRefusal": "head-missing", "takeoverRefusal": "head-missing"}
                and step["decision"] == {"status": "refused", "reason": "head-missing", "horizon": -1, "epoch": 0},
                "decision-drift",
            )
            main_results.append(dict(step["decision"], label=exp_label))
            continue

        snap = step["snapshot"]
        rollback = exp_label == "older-head-replay-refused"
        versions = _snapshot(snap, scope, previous, rollback=rollback)
        seen_versions.update(versions)
        prior_head = historical["head"]
        prior_generation = historical["generation"]
        writes = []
        for field in ("putCount", "preContactSocketsOpened", "headPutCountIncludingTakeover", "paginationPageCount"):
            if field in step:
                check(type(step[field]) is int, "invalid-count")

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
            _fields(proof, "ifNoneMatch storageClass sse etag etagDistinctFromSha256 putCount versionId")
            check(type(proof["putCount"]) is int, "genesis-proof-invalid")
            genesis = versions[snap["headVersion"]]
            writes = [_stored_put(scope, genesis)]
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
                all(type(x) is int for x in step["serverHttpStatuses"].values())
                and step["preContactSocketsOpened"] == 0
                and step["preContactRefusals"] == {
                    "foreignEndpoint": "foreign-endpoint-refused",
                    "foreignPort": "foreign-endpoint-refused",
                    "foreignBucket": "bucket-out-of-scope",
                    "outOfPrefix": "object-out-of-scope",
                    "writerHead": "immutable-writer-scope",
                    "headEvent": "head-writer-scope",
                    "observerPut": "observer-read-only",
                    "observerDelete": "observer-read-only",
                }
                and step["serverHttpStatuses"] == {
                    "outOfPrefixGet": 403,
                    "writerHeadPut": 403,
                    "headEventPut": 403,
                    "observerPut": 403,
                    "observerDelete": 403,
                    "writerDelete": 403,
                    "headDelete": 403,
                },
                "isolation-proof-invalid",
            )
        elif exp_label == "takeover-epoch-1":
            active = versions[snap["headVersion"]]
            writes = [_stored_put(scope, active, match=genesis.etag)]
            _same(step["fence"], parse_strict_json(active.body)["fence"], "takeover-proof-invalid")
            check(type(step["fence"]["epoch"]) is int and step["fence"] == {"epoch": 1, "owner": "writer-1"} and step["putCount"] == 1, "takeover-proof-invalid")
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
            _fields(step["lostEventAck"], "key reconciledRef putCount")
            _fields(step["lostGenBeforeCommit"], "key refusal putCount")
            check(all(type(step[k]["putCount"]) is int for k in ("lostEventAck", "lostGenBeforeCommit")),
                  "lost-ack-proof-invalid")
            ev0_ref = step["lostEventAck"]["reconciledRef"]
            ev0_ver = view.get(ev0_ref["key"], version=ev0_ref["version"]) if isinstance(ev0_ref, dict) else None
            check(
                step["lostEventAck"]["putCount"] == 1
                and step["lostEventAck"]["key"] == ev0_key
                and isinstance(ev0_ref, dict)
                and ev0_ref["key"] == ev0_key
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
            writes = [_stored_put(scope, versions[members_cut1[k]["version"]], drop=i == 0)
                      for i, k in enumerate(new_keys)]
            writes.extend(_stored_put(scope, versions[members_cut1[k]["version"]], conflict=True)
                          for k in sorted(members_cut1))
            writes.append(_put(scope, expected_gen1_key, expected_gen1_body,
                               status=None, fault="drop-before-commit", listed=0))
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
            # Independently verify committed cut-1 head is in the accepted ancestry of epoch-2 head!
            view = CapturedVersionView(prefix, snap["inventory"], snap["exact"])
            chain = head_history(view, prefix, view.get(prefix + "head.json", version=snap["headVersion"]))
            committed, publication = chain[-2]
            _same(step["subsequentTakeoverFence"], chain[-1][1]["fence"], "post-takeover-proof-invalid")
            check(committed.reference() == cut1_head_ref
                  and publication["previousHead"] == prior_head
                  and publication["fence"] == {"epoch": 1, "owner": "writer-1"}
                  and publication["generation"] == recomputed["generation"]
                  and recomputed["generation"]["key"] == expected_gen1_key,
                  "post-takeover-ancestry-missing")
        elif exp_label == "stale-writer-and-token-reuse-refused":
            _same(step["submittedFence"], publication["fence"], "stale-writer-proof-invalid")
            check(step["submittedFence"] != chain[-1][1]["fence"]
                  and step["reusedOwners"] == [h["fence"]["owner"] for _, h in chain[-2:]]
                  and genesis.etag != versions[snap["headVersion"]].etag, "stale-writer-proof-invalid")
            writes = [_put(scope, genesis.key, encode({"stale": True}), match=genesis.etag, status=412)]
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
                step["preparedPredecessorRef"] == prior_generation
                and step["preparedGenerationRef"] == step["reconciledGenerationRef"]
                and step["reconciledGenerationRef"] == recomputed["generation"]
                and step["headRef"] == recomputed["head"],
                "cut2-proof-invalid",
            )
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

        if exp_label.startswith("cut-") and exp_label != "cut-1-lost-event-ack-and-lost-gen-before-commit":
            writes = _publication_writes(scope, versions, previous, source_cuts, exp_horizon,
                                         restart=exp_horizon == 2, takeover=exp_horizon == 1)
        _check_writes(snap, writes, versions, previous)
        previous = versions
        main_results.append(dict(recomputed, label=exp_label))

    # Replay negativeProbes
    probes = packet["negativeProbes"]
    check(isinstance(probes, list) and len(probes) == len(EXPECTED_PROBES), "missing-negative-probe")
    probe_results = [
        _replay_probe(probe, scope, source_cuts, expected, seen_versions)
        for probe, expected in zip(probes, EXPECTED_PROBES, strict=True)
    ]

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
    parser.add_argument("--expected-digest", required=True, action="append")
    args = parser.parse_args()
    if len(args.expected_digest) != 1:
        parser.error("supply --expected-digest exactly once")
    result = verify_file(args.capture, args.expected_digest[0])
    print(
        f"Replayed {result['scope']['attemptId']}: "
        f"{len(result['mainLineage'])} main steps, {len(result['negativeProbes'])} negative probes."
    )
