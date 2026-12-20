"""Offline Story 4.33 capture harness exercising AC1–AC5 against disposable S3 fixtures.

Creates fresh per-scenario loopback S3 HTTP/XML fixtures under TMPDIR
(run-with-temp), verifies zero surviving sockets/files after every teardown,
and emits sanitized captures suitable for independent deterministic replay.
"""

from __future__ import annotations

import argparse
import http.client
import json
from pathlib import Path
import socket
import tempfile
from unittest.mock import patch

import adapter
import replay
from adapter import (
    Conflict,
    Refused,
    S3AuditObserver,
    S3CheckpointPublisher,
    S3Exporter,
    S3HeadPublisherClient,
    S3ObjectWriter,
    S3ReadOnlyObserver,
    S3TargetScope,
    Uncertain,
    create_immutable,
    encode,
    event_object,
    generation_object,
    namespace,
    prefixed_digest,
    raw_digest,
)
from s3_fixture import AUTH_SCHEME, FaultRule, LocalVersionedS3Fixture


ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[1]
ADAPTER_PATH = ROOT / "adapter.py"
CAPTURE_SCHEMA = replay.CAPTURE_SCHEMA
LIST_MAX_KEYS = 2
KMS_KEY_REF = "offline-fixture-kms-key-01"


def build_source_cuts(source_scope: dict[str, str], count: int = 5) -> list[dict]:
    """Build deterministic cumulative sealed source cuts mirroring Story 4.29."""
    cumulative_records: dict[str, dict] = {}
    cuts: list[dict] = []
    for horizon in range(count):
        ts = 100 + horizon * 10
        admin_ev = {
            "actor": "synthetic-actor",
            "effectMs": ts,
            "generation": horizon,
            "instance": source_scope["instance"],
            "kind": "GROUP_MEMBERSHIP_DELETE" if horizon % 2 == 0 else "GROUP_MEMBERSHIP_CREATE",
            "native": f"adm-{horizon:02d}",
            "operation": f"op-adm-{horizon:02d}",
            "realm": source_scope["realm"],
            "resource": "group-ordinary",
            "stream": "admin",
            "subject": "subject-01",
            "timestamp": ts,
        }
        user_ev = {
            "actor": "synthetic-actor",
            "effectMs": ts + 1,
            "generation": horizon,
            "instance": source_scope["instance"],
            "kind": "LOGIN" if horizon % 2 == 0 else "LOGOUT",
            "native": f"usr-{horizon:02d}",
            "operation": f"op-usr-{horizon:02d}",
            "realm": source_scope["realm"],
            "resource": "session-01",
            "stream": "user",
            "subject": "subject-01",
            "timestamp": ts + 1,
        }
        for ev in (admin_ev, user_ev):
            key = raw_digest(encode([ev["instance"], ev["realm"], ev["stream"], ev["native"]]))
            cumulative_records[key] = ev
        ordered = {k: cumulative_records[k] for k in sorted(cumulative_records)}
        admin_positions = sorted(
            [[e["timestamp"], e["native"]] for e in ordered.values() if e["stream"] == "admin"]
        )
        user_positions = sorted(
            [[e["timestamp"], e["native"]] for e in ordered.values() if e["stream"] == "user"]
        )
        cut = {
            "horizon": horizon,
            "ranges": {
                "admin": {
                    "count": len(admin_positions),
                    "first": admin_positions[0],
                    "last": admin_positions[-1],
                },
                "user": {
                    "count": len(user_positions),
                    "first": user_positions[0],
                    "last": user_positions[-1],
                },
            },
            "recordsSha256": raw_digest(encode(ordered)),
            "scope": dict(source_scope),
        }
        cuts.append({"cut": cut, "records": ordered})
    return cuts


def _cut_provider(cuts: list[dict]):
    def provide(horizon: int) -> tuple[dict, dict[str, dict]]:
        if not (0 <= horizon < len(cuts)):
            raise Refused("common-cut-open")
        item = cuts[horizon]
        return item["cut"], item["records"]

    return provide


def _assert_teardown(fixture: LocalVersionedS3Fixture, workspace_dir: Path) -> dict[str, object]:
    db_path = fixture.db_path
    fixture.close()
    socket_closed = fixture.sockets_closed
    db_removed = not db_path.exists()
    if not (fixture.closed and socket_closed and db_removed):
        raise RuntimeError("fixture-teardown-incomplete")
    return {
        "closed": fixture.closed,
        "socketClosed": socket_closed,
        "dbRemoved": db_removed,
        "workspaceTempScoped": workspace_dir.resolve().is_relative_to(Path(tempfile.gettempdir()).resolve()),
    }


def _make_clients(fixture: LocalVersionedS3Fixture) -> tuple[S3TargetScope, S3ObjectWriter, S3HeadPublisherClient, S3ReadOnlyObserver]:
    scope = S3TargetScope(
        endpoint=fixture.endpoint,
        bucket=fixture.bucket,
        prefix=fixture.prefix,
        kms_key_ref=fixture.kms_key_ref,
        expected_port=fixture.port,
        sdk_write_retries=0,
    )
    writer = S3ObjectWriter(scope, token=fixture.token_for("object-writer"))
    head_client = S3HeadPublisherClient(scope, token=fixture.token_for("head-publisher"))
    observer = S3ReadOnlyObserver(scope, token=fixture.token_for("read-only-observer"))
    return scope, writer, head_client, observer


def _raw_http_request(fixture: LocalVersionedS3Fixture, method: str, path: str, *, role: str, body: bytes = b"", headers: dict[str, str] | None = None) -> int:
    req_headers = {
        "Authorization": f"{AUTH_SCHEME} role={role},token={fixture.token_for(role)}",
        "Content-Length": str(len(body)),
    }
    if headers:
        req_headers.update(headers)
    conn = http.client.HTTPConnection(fixture.host, fixture.port, timeout=5.0)
    try:
        conn.request(method, path, body=body if body else None, headers=req_headers)
        resp = conn.getresponse()
        resp.read()
        return resp.status
    finally:
        conn.close()


def _expect_refusal(fn, exc_type=Refused) -> str:
    try:
        fn()
    except exc_type as exc:
        return str(exc)
    raise AssertionError(f"Expected {exc_type.__name__} but call succeeded.")


def _count_puts(wire_log: list[dict], *, key: str | None = None) -> int:
    return sum(
        1
        for entry in wire_log
        if entry.get("method") == "PUT" and (key is None or entry.get("key") == key)
    )


def _exact_read(entry: dict) -> dict:
    if entry["status"] != 200 or entry["checksumMode"] != "ENABLED":
        raise RuntimeError("unverified-readback")
    return {k: entry[k] for k in ("requestedVersionId", "versionId", "bodySha256")}


def _writes(log: list[dict]) -> list[dict]:
    """Project only validated PUTs and their own reconciliation reads, never auth headers."""
    writes = []
    for entry in log:
        if entry["method"] in ("PUT", "DELETE") and entry["status"] == 403:
            raise RuntimeError("unexpected-write-denial")
        if entry["method"] == "PUT":
            write = {k: entry.get(k) for k in (
                "role", "bucket", "key", "ifNoneMatch", "ifMatch", "checksumSha256",
                "storageClass", "sse", "kmsKeyRef", "status", "fault", "versionId",
                "committedVersionId", "etag",
            )}
            writes.append(write)
        elif writes and entry["role"] == writes[-1]["role"]:
            write = writes[-1]
            if (entry["method"] == "LIST_VERSIONS" and entry["prefix"] == write["key"]
                    and (write["role"] == "object-writer" or write["status"] is None)):
                if write["role"] == "head-publisher":
                    write["listed"] = write.get("listed", 0) + entry["returned"]
                else:
                    write.setdefault("listed", entry["returned"])
            elif (entry["method"] == "GET" and entry["key"] == write["key"]
                  and write["role"] == "head-publisher" and write["status"] is None):
                write.setdefault("historyReads", []).append(_exact_read(entry))
            elif (entry["method"] == "GET" and entry["key"] == write["key"]
                  and entry.get("requestedVersionId") and entry["status"] == 200 and "read" not in write
                  and (write["role"] == "object-writer" or entry["versionId"] in
                       (write["versionId"], write["committedVersionId"]))):
                write["read"] = _exact_read(entry)
    return writes


def _observe(fixture, observer, cuts, **kwargs):
    # Bound each action by the independent observation so observer GETs cannot
    # stand in for the writer's exact readback.
    operations = fixture.wire_log()
    fixture.clear_wire_log()
    snap, decision = observer.observe(cuts, **kwargs)
    reads = fixture.wire_log()
    fixture.clear_wire_log()
    if any(entry["method"] in ("PUT", "DELETE") for entry in reads):
        raise RuntimeError("unexpected-observer-write")
    snap["writes"] = _writes(operations)
    snap["readbacks"] = [
        _exact_read(e) for e in reads if e["method"] == "GET" and e.get("requestedVersionId")
    ]
    if any(e["role"] != "read-only-observer" or e.get("bucket") != fixture.bucket
           for e in reads if e["status"] == 200):
        raise RuntimeError("observer-scope-mismatch")
    snap["bucket"] = next(e["bucket"] for e in reads if e["method"] == "LIST_VERSIONS")
    return snap, decision


def _run_main_lineage(
    *,
    bucket: str,
    prefix: str,
    source_scope: dict[str, str],
    source_cuts: list[dict],
) -> tuple[list[dict], dict]:
    steps: list[dict] = []
    cut_fn = _cut_provider(source_cuts)

    with tempfile.TemporaryDirectory(prefix="hx433-main-") as tmp:
        workspace = Path(tmp)
        fixture = LocalVersionedS3Fixture(
            bucket=bucket,
            prefix=prefix,
            kms_key_ref=KMS_KEY_REF,
            workspace=workspace,
            default_max_keys=LIST_MAX_KEYS,
        )
        try:
            scope, writer, head_client, ro_client = _make_clients(fixture)
            publisher = S3CheckpointPublisher(head_client, source_scope, max_keys=LIST_MAX_KEYS)
            observer = S3AuditObserver(ro_client, max_keys=LIST_MAX_KEYS)

            # 1. Missing head before genesis
            history_err = _expect_refusal(publisher.history)
            takeover_err = _expect_refusal(lambda: publisher.takeover("writer-1", cut_provider=cut_fn))
            missing_reads = [e["status"] for e in fixture.wire_log()
                             if e["method"] == "GET" and e["key"] == prefix + "head.json"]
            steps.append(
                {
                    "label": "missing-head-before-genesis",
                    "headReadStatuses": missing_reads,
                    "kind": "refusal",
                    "prefix": prefix,
                    "observed": {"historyRefusal": history_err, "takeoverRefusal": takeover_err},
                    "decision": {"status": "refused", "reason": history_err, "horizon": -1, "epoch": 0},
                }
            )

            # 2. Genesis once on empty prefix
            genesis_ref = publisher.initialize()
            genesis_log = fixture.wire_log()
            genesis_put = next(e for e in genesis_log if e["method"] == "PUT")
            snap, dec = _observe(fixture, observer, source_cuts)
            steps.append(
                {
                    "label": "genesis",
                    "kind": "observation",
                    "prefix": prefix,
                    "putProof": {
                        "ifNoneMatch": genesis_put["ifNoneMatch"],
                        "storageClass": genesis_put["storageClass"],
                        "sse": genesis_put["sse"],
                        "etag": genesis_put["etag"],
                        "etagDistinctFromSha256": genesis_put["etag"].strip('"') != genesis_ref["sha256"],
                        "versionId": genesis_ref["version"],
                        "putCount": _count_puts(genesis_log, key=prefix + "head.json"),
                    },
                    "snapshot": snap,
                    "decision": dec,
                }
            )

            # 3. Reinitialization refused with history intact
            reinit_err = _expect_refusal(publisher.initialize)
            reinit_log = fixture.wire_log()
            snap, dec = _observe(fixture, observer, source_cuts)
            steps.append(
                {
                    "label": "reinit-refused",
                    "kind": "observation",
                    "prefix": prefix,
                    "refusal": reinit_err,
                    "putCount": _count_puts(reinit_log),
                    "snapshot": snap,
                    "decision": dec,
                }
            )

            # 4. AC1 isolation & role separation (0 sockets on foreign targets + HTTP 403 server-side)
            sockets_opened = 0
            foreign_bucket = "foreign-bucket" if bucket != "foreign-bucket" else "other-bucket"
            foreign_prefix = namespace("other", "attempt")
            if prefix == foreign_prefix:
                foreign_prefix = namespace("other", "alternate")
            foreign_port = fixture.port + 1 if fixture.port < 65535 else 65534

            def spy_create_connection(*args, **kwargs):
                nonlocal sockets_opened
                sockets_opened += 1
                raise AssertionError("unexpected-connection-attempt")

            with patch.object(socket, "create_connection", side_effect=spy_create_connection):
                foreign_endpoint_err = _expect_refusal(
                    lambda: S3TargetScope(
                        endpoint="https://s3.fr-par.scw.cloud",
                        bucket=bucket,
                        prefix=prefix,
                        kms_key_ref=KMS_KEY_REF,
                    )
                )
                foreign_port_err = _expect_refusal(
                    lambda: writer.get(prefix + "head.json", endpoint=f"http://127.0.0.1:{foreign_port}")
                )
                foreign_bucket_err = _expect_refusal(
                    lambda: writer.get(prefix + "head.json", bucket=foreign_bucket)
                )
                out_of_prefix_err = _expect_refusal(
                    lambda: writer.put_immutable(foreign_prefix + "events/a.json", b"{}")
                )
                writer_head_err = _expect_refusal(
                    lambda: writer.put_immutable(prefix + "head.json", b"{}")
                )
                head_event_err = _expect_refusal(
                    lambda: head_client.put_head_genesis(b"{}", key=prefix + "events/a.json")
                )
                observer_put_err = _expect_refusal(lambda: ro_client.put(prefix + "events/a.json", b"{}"))
                observer_del_err = _expect_refusal(lambda: ro_client.delete(prefix + "head.json"))

            # Direct server-side HTTP 403 capability checks (must not mutate store)
            create_headers = {
                "If-None-Match": "*",
                "x-amz-checksum-sha256": adapter.sha256_b64(b"{}"),
                "x-amz-storage-class": "STANDARD",
                "x-amz-server-side-encryption": "aws:kms",
                "x-amz-server-side-encryption-aws-kms-key-id": KMS_KEY_REF,
            }
            probes = (
                ("outOfPrefixGet", "GET", "read-only-observer", foreign_prefix + "head.json"),
                ("writerHeadPut", "PUT", "object-writer", prefix + "head.json"),
                ("headEventPut", "PUT", "head-publisher", prefix + "events/bad.json"),
                ("observerPut", "PUT", "read-only-observer", prefix + "events/bad.json"),
                ("observerDelete", "DELETE", "read-only-observer", prefix + "head.json"),
                ("writerDelete", "DELETE", "object-writer", prefix + "head.json"),
                ("headDelete", "DELETE", "head-publisher", prefix + "head.json"),
            )
            http_checks = {}
            for name, method, role, key in probes:
                status = _raw_http_request(
                    fixture, method, f"/{bucket}/{key}", role=role,
                    body=b"{}" if method == "PUT" else b"",
                    headers=create_headers if method == "PUT" else None,
                )
                log = fixture.wire_log()
                if status != 403 or len(log) != 1 or (
                    log[0]["method"], log[0]["role"], log[0]["key"], log[0]["status"]
                ) != (method, role, key, status):
                    raise RuntimeError("role-probe-mismatch")
                http_checks[name] = status
                fixture.clear_wire_log()
            snap, dec = _observe(fixture, observer, source_cuts)
            steps.append(
                {
                    "label": "isolation-and-roles",
                    "kind": "observation",
                    "prefix": prefix,
                    "preContactSocketsOpened": sockets_opened,
                    "preContactRefusals": {
                        "foreignEndpoint": foreign_endpoint_err,
                        "foreignPort": foreign_port_err,
                        "foreignBucket": foreign_bucket_err,
                        "outOfPrefix": out_of_prefix_err,
                        "writerHead": writer_head_err,
                        "headEvent": head_event_err,
                        "observerPut": observer_put_err,
                        "observerDelete": observer_del_err,
                    },
                    "serverHttpStatuses": http_checks,
                    "snapshot": snap,
                    "decision": dec,
                }
            )

            # 5. Takeover to epoch 1 (writer-1)
            fence_1, _ = publisher.takeover("writer-1", cut_provider=cut_fn)
            takeover_1_log = fixture.wire_log()
            snap, dec = _observe(fixture, observer, source_cuts)
            steps.append(
                {
                    "label": "takeover-epoch-1",
                    "kind": "observation",
                    "prefix": prefix,
                    "fence": fence_1,
                    "putCount": _count_puts(takeover_1_log, key=prefix + "head.json"),
                    "snapshot": snap,
                    "decision": dec,
                }
            )

            # 6. Normal cut 0 with multi-page ListObjectVersions
            exporter_1 = S3Exporter(cut_fn, writer, publisher, fence_1, max_keys=LIST_MAX_KEYS)
            gen0_ref, head0_ref, _ = exporter_1.publish_next()
            cut0_log = fixture.wire_log()
            snap, dec = _observe(fixture, observer, source_cuts)
            steps.append(
                {
                    "label": "cut-0-normal",
                    "kind": "observation",
                    "prefix": prefix,
                    "generationRef": gen0_ref,
                    "headRef": head0_ref,
                    "eventPutHeadersChecked": all(
                        e["ifNoneMatch"] == "*"
                        and e["storageClass"] == "STANDARD"
                        and e["sse"] == "aws:kms"
                        and bool(e["checksumSha256"])
                        for e in cut0_log
                        if e["method"] == "PUT" and e["key"] != prefix + "head.json"
                    ),
                    "snapshot": snap,
                    "decision": dec,
                }
            )

            # 7. Cut 1: lost event ack AFTER commit + lost generation ack BEFORE commit
            cut1_records = source_cuts[1]["records"]
            new_keys = sorted(set(cut1_records) - set(source_cuts[0]["records"]))
            first_new_rel = "events/" + new_keys[0] + ".json"
            fixture.arm_fault(FaultRule(action="drop-after-commit", method="PUT", relative_key=first_new_rel))
            # The generation key includes the actual event version IDs.
            prev_head_ver, _ = publisher.history()[-1]
            ev0_key = event_object(prefix, new_keys[0])
            ev0_body = encode(cut1_records[new_keys[0]])
            ev0_ref = create_immutable(writer, writer, ev0_key, ev0_body, max_keys=LIST_MAX_KEYS)
            if not any(e.get("fault") == "drop-after-commit" and e.get("committedVersionId") == ev0_ref["version"]
                       for e in fixture.wire_log() if e.get("key") == ev0_key):
                raise RuntimeError("event-drop-not-observed")
            ev0_puts = _count_puts(fixture.wire_log(), key=ev0_key)

            ev1_key = event_object(prefix, new_keys[1])
            ev1_body = encode(cut1_records[new_keys[1]])
            ev1_ref = create_immutable(writer, writer, ev1_key, ev1_body, max_keys=LIST_MAX_KEYS)

            # Build exact generation object key for cut 1 prepared at prev_head_ver
            prior_gen0 = adapter.read_generation(writer, prefix, gen0_ref, max_keys=LIST_MAX_KEYS)
            members_cut1 = dict(prior_gen0["members"])
            members_cut1[new_keys[0]] = ev0_ref
            members_cut1[new_keys[1]] = ev1_ref
            gen1_body = encode(
                {
                    "preparedAt": prev_head_ver.reference(),
                    "fence": fence_1,
                    "predecessor": gen0_ref,
                    "cut": source_cuts[1]["cut"],
                    "members": members_cut1,
                }
            )
            gen1_key = generation_object(prefix, gen1_body)
            gen1_rel = gen1_key.removeprefix(prefix)

            fixture.arm_fault(FaultRule(action="drop-before-commit", method="PUT", relative_key=gen1_rel))
            gen1_uncertain_err = _expect_refusal(exporter_1.publish_next, exc_type=Uncertain)
            gen1_puts = _count_puts(fixture.wire_log(), key=gen1_key)
            snap, dec = _observe(fixture, observer, source_cuts)
            steps.append(
                {
                    "label": "cut-1-lost-event-ack-and-lost-gen-before-commit",
                    "kind": "observation",
                    "prefix": prefix,
                    "lostEventAck": {
                        "key": ev0_key,
                        "reconciledRef": ev0_ref,
                        "putCount": ev0_puts,
                    },
                    "lostGenBeforeCommit": {
                        "key": gen1_key,
                        "refusal": gen1_uncertain_err,
                        "putCount": gen1_puts,
                    },
                    "snapshot": snap,
                    "decision": dec,
                }
            )

            # 8. Empty-local-state restart #1 (before generation commit) + lost head ack AFTER commit
            #    followed immediately by concurrent writer-2 takeover BEFORE the lost ack returns!
            publisher_r1 = S3CheckpointPublisher(head_client, source_scope, max_keys=LIST_MAX_KEYS)
            exporter_r1 = S3Exporter(cut_fn, writer, publisher_r1, fence_1, max_keys=LIST_MAX_KEYS)
            takeover_holder: dict[str, object] = {}

            def concurrent_takeover() -> None:
                pub_2 = S3CheckpointPublisher(head_client, source_scope, max_keys=LIST_MAX_KEYS)
                fence_2_val, head_2_ref = pub_2.takeover("writer-2", cut_provider=cut_fn)
                takeover_holder["fence"] = fence_2_val
                takeover_holder["headRef"] = head_2_ref

            fixture.arm_fault(
                FaultRule(
                    action="drop-after-commit",
                    method="PUT",
                    relative_key="head.json",
                    after_commit_callback=concurrent_takeover,
                )
            )
            gen1_ref, head1_ref, _ = exporter_r1.publish_next()
            post_takeover_log = fixture.wire_log()
            fence_2 = takeover_holder["fence"]
            head_takeover_2_ref = takeover_holder["headRef"]
            # Notice: writer-1's head CAS PUT was issued ONCE, dropped after commit,
            # writer-2 took over (1 PUT), and writer-1 reconciled its committed cut-1 head from history!
            head_puts_in_step = _count_puts(post_takeover_log, key=prefix + "head.json")
            snap, dec = _observe(fixture, observer, source_cuts)
            steps.append(
                {
                    "label": "cut-1-restart-and-lost-head-ack-post-takeover",
                    "kind": "observation",
                    "prefix": prefix,
                    "reconciledCut1HeadRef": head1_ref,
                    "subsequentTakeoverFence": fence_2,
                    "subsequentTakeoverHeadRef": head_takeover_2_ref,
                    "headPutCountIncludingTakeover": head_puts_in_step,
                    "snapshot": snap,
                    "decision": dec,
                }
            )

            # 9. Stale writer (writer-1 at epoch 1), stale ETag CAS, and reused writer token refusals
            stale_exporter_err = _expect_refusal(exporter_r1.publish_next)
            stale_etag_err = _expect_refusal(
                lambda: head_client.put_head_cas(encode({"stale": True}), if_match=genesis_put["etag"]),
                exc_type=Conflict,
            )
            reused_token_1_err = _expect_refusal(lambda: publisher_r1.takeover("writer-1", cut_provider=cut_fn))
            reused_token_2_err = _expect_refusal(lambda: publisher_r1.takeover("writer-2", cut_provider=cut_fn))
            snap, dec = _observe(fixture, observer, source_cuts)
            steps.append(
                {
                    "label": "stale-writer-and-token-reuse-refused",
                    "kind": "observation",
                    "prefix": prefix,
                    "submittedFence": fence_1,
                    "reusedOwners": ["writer-1", "writer-2"],
                    "refusals": {
                        "staleWriter": stale_exporter_err,
                        "staleEtagCas": stale_etag_err,
                        "reusedToken1": reused_token_1_err,
                        "reusedToken2": reused_token_2_err,
                    },
                    "snapshot": snap,
                    "decision": dec,
                }
            )

            # 10. Empty-local-state restart #2: prepare cut 2 (events + generation), discard local state
            #     BEFORE head CAS, then fresh exporter/publisher reconciles via 412 and publishes head CAS!
            publisher_w2a = S3CheckpointPublisher(head_client, source_scope, max_keys=LIST_MAX_KEYS)
            exporter_w2a = S3Exporter(cut_fn, writer, publisher_w2a, fence_2, max_keys=LIST_MAX_KEYS)
            prepared_pred, prepared_gen2, _ = exporter_w2a.prepare_next()
            # Discard local state completely before head CAS
            del exporter_w2a, publisher_w2a
            publisher_w2b = S3CheckpointPublisher(head_client, source_scope, max_keys=LIST_MAX_KEYS)
            exporter_w2b = S3Exporter(cut_fn, writer, publisher_w2b, fence_2, max_keys=LIST_MAX_KEYS)
            gen2_ref, head2_ref, _ = exporter_w2b.publish_next()
            if gen2_ref != prepared_gen2 or prepared_pred != gen1_ref:
                raise RuntimeError("restart-generation-mismatch")
            snap, dec = _observe(fixture, observer, source_cuts)
            steps.append(
                {
                    "label": "cut-2-empty-state-restart-before-head-cas",
                    "kind": "observation",
                    "prefix": prefix,
                    "preparedPredecessorRef": prepared_pred,
                    "preparedGenerationRef": prepared_gen2,
                    "reconciledGenerationRef": gen2_ref,
                    "headRef": head2_ref,
                    "snapshot": snap,
                    "decision": dec,
                }
            )

            # 11. Empty-local-state restart #3: commit cut 3 head CAS, discard local state AFTER head CAS,
            #     fresh exporter/publisher recovers authoritative frontier from S3 and publishes cut 4!
            gen3_ref, head3_ref, _ = exporter_w2b.publish_next()
            snap3, dec3 = _observe(fixture, observer, source_cuts)
            steps.append(
                {
                    "label": "cut-3-before-post-cas-restart",
                    "kind": "observation",
                    "prefix": prefix,
                    "generationRef": gen3_ref,
                    "headRef": head3_ref,
                    "snapshot": snap3,
                    "decision": dec3,
                }
            )
            del exporter_w2b, publisher_w2b
            publisher_w2c = S3CheckpointPublisher(head_client, source_scope, max_keys=LIST_MAX_KEYS)
            exporter_w2c = S3Exporter(cut_fn, writer, publisher_w2c, fence_2, max_keys=LIST_MAX_KEYS)
            gen4_ref, head4_ref, _ = exporter_w2c.publish_next()
            snap4, dec4 = _observe(fixture, observer, source_cuts)
            steps.append(
                {
                    "label": "cut-4-after-post-cas-restart",
                    "kind": "observation",
                    "prefix": prefix,
                    "generationRef": gen4_ref,
                    "headRef": head4_ref,
                    "paginationPageCount": len(snap4["pages"]),
                    "snapshot": snap4,
                    "decision": dec4,
                }
            )

            # 12. Older valid head replay refused (non-regression)
            older_snap, older_dec = _observe(fixture, observer, source_cuts, override_head_version=head1_ref["version"])
            steps.append(
                {
                    "label": "older-head-replay-refused",
                    "kind": "observation",
                    "prefix": prefix,
                    "replayedHeadVersion": head1_ref["version"],
                    "snapshot": older_snap,
                    "decision": older_dec,
                }
            )
        finally:
            teardown = _assert_teardown(fixture, workspace)

    return steps, teardown


def _seed_cut0_fixture(bucket: str, prefix: str, source_scope: dict[str, str], source_cuts: list[dict], workspace: Path):
    fixture = LocalVersionedS3Fixture(
        bucket=bucket,
        prefix=prefix,
        kms_key_ref=KMS_KEY_REF,
        workspace=workspace,
        default_max_keys=LIST_MAX_KEYS,
    )
    try:
        _, writer, head_client, ro_client = _make_clients(fixture)
        publisher = S3CheckpointPublisher(head_client, source_scope, max_keys=LIST_MAX_KEYS)
        observer = S3AuditObserver(ro_client, max_keys=LIST_MAX_KEYS)
        publisher.initialize()
        fence, _ = publisher.takeover("probe-writer", cut_provider=_cut_provider(source_cuts))
        exporter = S3Exporter(_cut_provider(source_cuts), writer, publisher, fence, max_keys=LIST_MAX_KEYS)
        gen0_ref, head0_ref, _ = exporter.publish_next()
        base_snap, base_dec = _observe(fixture, observer, source_cuts)
        return fixture, writer, head_client, ro_client, publisher, observer, exporter, fence, gen0_ref, head0_ref, base_snap, base_dec
    except BaseException:
        fixture.close()
        raise


def _generation_probe(label, index, bucket, prefix, source_scope, source_cuts):
    """Prepare a successor with controlled member corruption or a lost generation receipt."""
    with tempfile.TemporaryDirectory(prefix=f"hx433-p{index}-") as tmp:
        ws = Path(tmp)
        fixture, writer, _, _, publisher, observer, _, fence, pred, anchor, base_snap, base_dec = _seed_cut0_fixture(
            bucket, prefix, source_scope, source_cuts, ws
        )
        try:
            result = {"label": label, "prefix": prefix, "baselineSnapshot": base_snap, "baselineDecision": base_dec}
            members = dict(adapter.read_generation(writer, prefix, pred, max_keys=LIST_MAX_KEYS)["members"])
            if label == "tampered-sha256-mismatch":
                k = min(members)
                rel = f"events/{k}.json"
                fixture.arm_fault(FaultRule(action="corrupt-readback-body", method="GET", relative_key=rel))
                result["wireReadbackRefusal"] = _expect_refusal(lambda: writer.get(prefix + rel, version=members[k]["version"]))
                read = fixture.wire_log()[-1]
                result["corruptRead"] = {**_exact_read(read), "fault": read["fault"]}
                members[k] = {**members[k], "sha256": "0" * 64}
            for k in sorted(set(source_cuts[1]["records"]) - set(source_cuts[0]["records"])):
                members[k] = create_immutable(
                    writer, writer, event_object(prefix, k), encode(source_cuts[1]["records"][k]), max_keys=LIST_MAX_KEYS
                )
                if label == "tampered-wrong-version-id":
                    members[k] = {**members[k], "version": "v999999-wrong"}
            body = encode({
                "preparedAt": anchor, "fence": fence, "predecessor": pred,
                "cut": source_cuts[1]["cut"], "members": members,
            })
            key = generation_object(prefix, body)
            if label == "lost-generation-after-commit":
                fixture.arm_fault(FaultRule(action="drop-after-commit", method="PUT", relative_key=key.removeprefix(prefix)))
            ref = create_immutable(writer, writer, key, body, max_keys=LIST_MAX_KEYS)
            if label == "lost-generation-after-commit":
                result["reconciledRef"] = ref
            else:
                result["attempted"] = {"fence": fence, "predecessor": pred, "generation": ref}
                result["publisherRefusal"] = _expect_refusal(
                    lambda: publisher.publish(fence, pred, ref, cut_provider=_cut_provider(source_cuts))
                )
            result["snapshot"], result["decision"] = _observe(fixture, observer, source_cuts)
        finally:
            teardown = _assert_teardown(fixture, ws)
    return result, teardown


def _run_negative_probes(
    *,
    bucket: str,
    prefix: str,
    source_scope: dict[str, str],
    source_cuts: list[dict],
) -> tuple[list[dict], list[dict]]:
    probes: list[dict] = []
    teardowns: list[dict] = []

    # Probe 1: 409 ConditionalRequestConflict (matching reconciles, mismatched refuses, 0 retries)
    with tempfile.TemporaryDirectory(prefix="hx433-p1-") as tmp:
        ws = Path(tmp)
        fixture, writer, _, _, _, observer, _, _, _, _, base_snap, base_dec = _seed_cut0_fixture(
            bucket, prefix, source_scope, source_cuts, ws
        )
        try:
            k0 = sorted(source_cuts[0]["records"])[0]
            ev_key = event_object(prefix, k0)
            ev_rel = ev_key.removeprefix(prefix)
            ev_body = encode(source_cuts[0]["records"][k0])
            fixture.arm_fault(FaultRule(action="conflict-409", method="PUT", relative_key=ev_rel))
            reconciled = create_immutable(writer, writer, ev_key, ev_body, max_keys=LIST_MAX_KEYS)
            match_log = fixture.wire_log()

            fixture.arm_fault(FaultRule(action="conflict-409", method="PUT", relative_key=ev_rel))
            mismatch_err = _expect_refusal(
                lambda: create_immutable(writer, writer, ev_key, encode({"tampered": True}), max_keys=LIST_MAX_KEYS)
            )
            mismatch_log = fixture.wire_log()[len(match_log):]
            snap, dec = _observe(fixture, observer, source_cuts)
            probes.append(
                {
                    "label": "conflict-409-conditional",
                    "prefix": prefix,
                    "baselineSnapshot": base_snap,
                    "baselineDecision": base_dec,
                    "snapshot": snap,
                    "observerDecision": dec,
                    "matchingStatus": next(e["status"] for e in match_log if e["method"] == "PUT"),
                    "matchingPutCount": _count_puts(match_log, key=ev_key),
                    "reconciledRef": reconciled,
                    "mismatchStatus": next(e["status"] for e in mismatch_log if e["method"] == "PUT"),
                    "mismatchPutCount": _count_puts(mismatch_log, key=ev_key),
                    "mismatchRefusal": mismatch_err,
                    "decision": {"status": "refused", "reason": mismatch_err, "horizon": 0},
                }
            )
        finally:
            teardowns.append(_assert_teardown(fixture, ws))

    # Probe 2: Delete-marker conflict (injected 412, natural S3 200 caught by require_unique_version,
    #          head.json If-Match 412) + multi-page ListObjectVersions preserving DeleteMarker
    with tempfile.TemporaryDirectory(prefix="hx433-p2-") as tmp:
        ws = Path(tmp)
        fixture, writer, head_client, _, publisher, observer, exporter, fence, _, _, base_snap, base_dec = _seed_cut0_fixture(
            bucket, prefix, source_scope, source_cuts, ws
        )
        try:
            k1 = sorted(set(source_cuts[1]["records"]) - set(source_cuts[0]["records"]))[0]
            pred, gen1_ref, _ = exporter.prepare_next()
            start = len(fixture.wire_log())
            ev1_key = prefix + "events/marker.json"
            ev1_rel = ev1_key.removeprefix(prefix)
            ev1_body = encode(source_cuts[1]["records"][k1])
            dm_vid = fixture.inject_delete_marker(ev1_key)

            # (a) Injected 412 against delete marker -> fail closed with 0 new versions
            fixture.arm_fault(FaultRule(action="conflict-412", method="PUT", relative_key=ev1_rel))
            injected_412_err = _expect_refusal(
                lambda: create_immutable(writer, writer, ev1_key, ev1_body, max_keys=LIST_MAX_KEYS)
            )
            injected_log = fixture.wire_log()[start:]
            versions_after_412 = writer.inventory(for_key=ev1_key, max_keys=LIST_MAX_KEYS)

            # (b) Natural S3 200 over delete marker -> require_unique_version fails closed
            natural_200_err = _expect_refusal(
                lambda: create_immutable(writer, writer, ev1_key, ev1_body, max_keys=LIST_MAX_KEYS)
            )
            natural_log = fixture.wire_log()[start + len(injected_log):]

            # (c) head.json If-Match 412 against a delete marker -> fails closed without new version
            head_latest = head_client.get(prefix + "head.json")
            if head_latest is None:
                raise RuntimeError("missing-head-before-marker")
            head_start = len(fixture.wire_log())
            head_dm_vid = fixture.inject_delete_marker(prefix + "head.json")
            head_dm_err = _expect_refusal(
                lambda: head_client.put_head_cas(encode({"afterDm": True}), if_match=head_latest.etag),
                exc_type=Conflict,
            )
            head_dm_log = fixture.wire_log()[head_start:]
            pub_err = _expect_refusal(
                lambda: publisher.publish(fence, pred, gen1_ref, cut_provider=_cut_provider(source_cuts))
            )

            snap, dec = _observe(fixture, observer, source_cuts)
            probes.append(
                {
                    "label": "conflict-delete-marker-and-pagination",
                    "prefix": prefix,
                    "baselineSnapshot": base_snap,
                    "baselineDecision": base_dec,
                    "publisherRefusal": pub_err,
                    "attempted": {"fence": fence, "predecessor": pred, "generation": gen1_ref},
                    "deleteMarkerVersionId": dm_vid,
                    "headDeleteMarkerVersionId": head_dm_vid,
                    "putConflictStatus": next(e["status"] for e in injected_log if e["method"] == "PUT"),
                    "putCount": _count_puts(injected_log, key=ev1_key),
                    "putRefusal": injected_412_err,
                    "versionsAfterInjected412": len(versions_after_412),
                    "natural200Status": next(e["status"] for e in natural_log if e["method"] == "PUT"),
                    "natural200PutCount": _count_puts(natural_log, key=ev1_key),
                    "natural200Refusal": natural_200_err,
                    "headIfMatchStatus": next(e["status"] for e in head_dm_log if e["method"] == "PUT"),
                    "headIfMatchPutCount": _count_puts(head_dm_log, key=prefix + "head.json"),
                    "headIfMatchRefusal": head_dm_err,
                    "snapshot": snap,
                    "decision": dec,
                }
            )
        finally:
            teardowns.append(_assert_teardown(fixture, ws))

    # Probe 3: Lost head ack BEFORE commit -> halts fail-closed with 0 duplicate PUTs
    with tempfile.TemporaryDirectory(prefix="hx433-p3-") as tmp:
        ws = Path(tmp)
        fixture, writer, _, _, publisher, observer, exporter, fence, _, _, base_snap, base_dec = _seed_cut0_fixture(
            bucket, prefix, source_scope, source_cuts, ws
        )
        try:
            pred, gen1_ref, _ = exporter.prepare_next()
            fixture.arm_fault(FaultRule(action="drop-before-commit", method="PUT", relative_key="head.json"))
            head_uncertain_err = _expect_refusal(
                lambda: publisher.publish(fence, pred, gen1_ref, cut_provider=_cut_provider(source_cuts)),
                exc_type=Uncertain,
            )
            head_log = fixture.wire_log()
            snap, dec = _observe(fixture, observer, source_cuts)
            probes.append(
                {
                    "label": "lost-head-ack-before-commit",
                    "prefix": prefix,
                    "baselineSnapshot": base_snap,
                    "baselineDecision": base_dec,
                    "headPutCount": _count_puts(head_log, key=prefix + "head.json"),
                    "headRefusal": head_uncertain_err,
                    "attempted": {"fence": fence, "predecessor": pred, "generation": gen1_ref},
                    "snapshot": snap,
                    "decision": dec,
                }
            )
        finally:
            teardowns.append(_assert_teardown(fixture, ws))

    # Probe 4: Empty and "null" VersionId refused
    with tempfile.TemporaryDirectory(prefix="hx433-p4-") as tmp:
        ws = Path(tmp)
        fixture = LocalVersionedS3Fixture(
            bucket=bucket,
            prefix=prefix,
            kms_key_ref=KMS_KEY_REF,
            workspace=ws,
            default_max_keys=LIST_MAX_KEYS,
        )
        try:
            _, writer, _, ro_client = _make_clients(fixture)
            fixture.arm_fault(FaultRule(action="bad-version-id", method="PUT", relative_key="events/empty-vid.json", value=""))
            empty_err = _expect_refusal(lambda: writer.put_immutable(prefix + "events/empty-vid.json", encode({"a": 1})))
            fixture.arm_fault(FaultRule(action="bad-version-id", method="PUT", relative_key="events/null-vid.json", value="null"))
            null_err = _expect_refusal(lambda: writer.put_immutable(prefix + "events/null-vid.json", encode({"a": 2})))
            snap, dec = _observe(fixture, S3AuditObserver(ro_client, max_keys=LIST_MAX_KEYS), source_cuts)
            probes.append(
                {
                    "label": "empty-and-null-version-id",
                    "prefix": prefix,
                    "snapshot": snap,
                    "observerDecision": dec,
                    "emptyVersionRefusal": empty_err,
                    "nullVersionRefusal": null_err,
                    "decision": {"status": "refused", "reason": empty_err, "horizon": -1},
                }
            )
        finally:
            teardowns.append(_assert_teardown(fixture, ws))

    # Probe 5: Truncated ListObjectVersions scan refused
    with tempfile.TemporaryDirectory(prefix="hx433-p5-") as tmp:
        ws = Path(tmp)
        fixture, _, _, ro_client, _, _, _, _, _, _, base_snap, base_dec = _seed_cut0_fixture(
            bucket, prefix, source_scope, source_cuts, ws
        )
        try:
            fixture.arm_fault(FaultRule(action="truncate-list", method="GET"))
            trunc_err = _expect_refusal(lambda: ro_client.inventory_pages(max_keys=LIST_MAX_KEYS))
            page, = fixture.wire_log()
            probes.append(
                {
                    "label": "truncated-list-scan",
                    "prefix": prefix,
                    "baselineSnapshot": base_snap,
                    "baselineDecision": base_dec,
                    "page": {k: page[k] for k in (
                        "bucket", "prefix", "role", "status", "maxKeys", "keyMarker", "versionIdMarker",
                        "isTruncated", "nextKeyMarker", "nextVersionIdMarker", "returned", "fault",
                    )},
                    "refusal": trunc_err,
                    "decision": {"status": "refused", "reason": trunc_err, "horizon": 0},
                }
            )
        finally:
            teardowns.append(_assert_teardown(fixture, ws))

    # Probes 6 and 7 each introduce one kind of bad member reference.
    for index, label in enumerate(("tampered-wrong-version-id", "tampered-sha256-mismatch"), 6):
        result, teardown = _generation_probe(label, index, bucket, prefix, source_scope, source_cuts)
        probes.append(result)
        teardowns.append(teardown)

    # Probe 8: Non-unique version on immutable key (publisher + observer fail closed)
    with tempfile.TemporaryDirectory(prefix="hx433-p8-") as tmp:
        ws = Path(tmp)
        fixture, writer, _, _, publisher, observer, exporter, fence, gen0_ref, _, base_snap, base_dec = _seed_cut0_fixture(
            bucket, prefix, source_scope, source_cuts, ws
        )
        try:
            pred, gen1_ref, _ = exporter.prepare_next()
            k0 = sorted(source_cuts[0]["records"])[0]
            ev0_key = event_object(prefix, k0)
            fixture.inject_raw_version(ev0_key, encode(source_cuts[0]["records"][k0]))
            pub_err = _expect_refusal(
                lambda: publisher.publish(fence, pred, gen1_ref, cut_provider=_cut_provider(source_cuts))
            )
            snap, dec = _observe(fixture, observer, source_cuts)
            probes.append(
                {
                    "label": "tampered-non-unique-version",
                    "prefix": prefix,
                    "baselineSnapshot": base_snap,
                    "baselineDecision": base_dec,
                    "publisherRefusal": pub_err,
                    "attempted": {"fence": fence, "predecessor": pred, "generation": gen1_ref},
                    "snapshot": snap,
                    "decision": dec,
                }
            )
        finally:
            teardowns.append(_assert_teardown(fixture, ws))

    # Probe 9: Unexplained extra object in prefix (publisher + observer fail closed holding frontier)
    with tempfile.TemporaryDirectory(prefix="hx433-p9-") as tmp:
        ws = Path(tmp)
        fixture, _, _, _, publisher, observer, exporter, fence, _, _, base_snap, base_dec = _seed_cut0_fixture(
            bucket, prefix, source_scope, source_cuts, ws
        )
        try:
            pred, gen1_ref, _ = exporter.prepare_next()
            rogue_key = prefix + "extra/rogue.json"
            fixture.inject_raw_version(rogue_key, encode({"rogue": True}))
            pub_err = _expect_refusal(
                lambda: publisher.publish(fence, pred, gen1_ref, cut_provider=_cut_provider(source_cuts))
            )
            snap, dec = _observe(fixture, observer, source_cuts)
            probes.append(
                {
                    "label": "tampered-unexplained-extra-object",
                    "prefix": prefix,
                    "baselineSnapshot": base_snap,
                    "baselineDecision": base_dec,
                    "rogueKey": rogue_key,
                    "publisherRefusal": pub_err,
                    "attempted": {"fence": fence, "predecessor": pred, "generation": gen1_ref},
                    "snapshot": snap,
                    "decision": dec,
                }
            )
        finally:
            teardowns.append(_assert_teardown(fixture, ws))

    # Probe 10: no event version may survive a pre-commit drop.
    with tempfile.TemporaryDirectory(prefix="hx433-p10-") as tmp:
        ws = Path(tmp)
        fixture, writer, _, _, _, observer, _, _, _, _, base_snap, base_dec = _seed_cut0_fixture(
            bucket, prefix, source_scope, source_cuts, ws
        )
        try:
            k = min(set(source_cuts[1]["records"]) - set(source_cuts[0]["records"]))
            key = event_object(prefix, k)
            fixture.arm_fault(FaultRule(action="drop-before-commit", method="PUT", relative_key=key.removeprefix(prefix)))
            err = _expect_refusal(lambda: create_immutable(
                writer, writer, key, encode(source_cuts[1]["records"][k]), max_keys=LIST_MAX_KEYS
            ), exc_type=Uncertain)
            snap, dec = _observe(fixture, observer, source_cuts)
            probes.append({
                "label": "lost-event-before-commit", "prefix": prefix,
                "baselineSnapshot": base_snap, "baselineDecision": base_dec,
                "eventRefusal": err, "snapshot": snap, "decision": dec,
            })
        finally:
            teardowns.append(_assert_teardown(fixture, ws))

    result, teardown = _generation_probe("lost-generation-after-commit", 11, bucket, prefix, source_scope, source_cuts)
    probes.append(result)
    teardowns.append(teardown)
    return probes, teardowns


def run_capture(
    *,
    run_id: str,
    attempt_id: str,
    bucket: str,
    epoch: str,
    baseline: str,
) -> dict:
    """Execute the full AC1–AC5 suite on fresh disposable fixtures and return one sanitized capture."""
    producer = replay.producer_digests()
    prefix = namespace(run_id, attempt_id)
    source_scope = {
        "instance": f"offline-source-{attempt_id}",
        "realm": f"hx419-{run_id}-{attempt_id}",
        "epoch": epoch,
        "baseline": baseline,
    }
    source_cuts = build_source_cuts(source_scope, count=5)
    main_steps, main_teardown = _run_main_lineage(
        bucket=bucket,
        prefix=prefix,
        source_scope=source_scope,
        source_cuts=source_cuts,
    )
    probes, probe_teardowns = _run_negative_probes(
        bucket=bucket,
        prefix=prefix,
        source_scope=source_scope,
        source_cuts=source_cuts,
    )
    all_teardowns = [main_teardown, *probe_teardowns]
    capture = {
        "schema": CAPTURE_SCHEMA,
        "producer": producer,
        "scope": {
            "runId": run_id,
            "attemptId": attempt_id,
            "bucket": bucket,
            "prefix": prefix,
            "sourceScope": source_scope,
        },
        "protocol": {
            "service": "offline-s3-http-xml-fixture",
            "storageClass": "STANDARD",
            "sse": "aws:kms",
            "kmsKeyRef": KMS_KEY_REF,
            "sdkWriteRetries": 0,
            "listMaxKeys": LIST_MAX_KEYS,
            "eventAndGenerationCreate": "If-None-Match: *",
            "headCreate": "If-None-Match: *",
            "headTakeoverAndPublication": "If-Match: observed-etag",
        },
        "adapter": {
            "path": ADAPTER_PATH.relative_to(REPO).as_posix(),
            "sha256": prefixed_digest(ADAPTER_PATH.read_bytes()),
        },
        "sourceCuts": source_cuts,
        "mainLineage": main_steps,
        "negativeProbes": probes,
        "teardown": {
            "fixtureCount": len(all_teardowns),
            "allClosed": all(item["closed"] for item in all_teardowns),
            "survivingSockets": sum(0 if item["socketClosed"] else 1 for item in all_teardowns),
            "survivingFiles": sum(0 if item["dbRemoved"] else 1 for item in all_teardowns),
            "allTempScoped": all(item["workspaceTempScoped"] for item in all_teardowns),
        },
    }
    replay.replay_capture(capture)
    return capture


def render_json(obj: object) -> bytes:
    return (json.dumps(obj, sort_keys=True, indent=2, allow_nan=False) + "\n").encode("utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--attempt-id", required=True)
    parser.add_argument("--bucket", required=True)
    parser.add_argument("--epoch", required=True)
    parser.add_argument("--baseline", required=True)
    parser.add_argument("--run-id", default="offline")
    args = parser.parse_args()

    capture = run_capture(
        run_id=args.run_id,
        attempt_id=args.attempt_id,
        bucket=args.bucket,
        epoch=args.epoch,
        baseline=args.baseline,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    data = render_json(capture)
    args.output.write_bytes(data)
    print(prefixed_digest(data))


if __name__ == "__main__":
    main()
