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
CAPTURE_SCHEMA = "hexalith.identity-sink.capture.v1"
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
    port = fixture.port
    fixture.close()
    socket_closed = False
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.5):
            socket_closed = False
    except ConnectionRefusedError:
        socket_closed = True
    except OSError as exc:
        raise RuntimeError("fixture-teardown-unverified") from exc
    workspace_empty = not any(workspace_dir.iterdir())
    if not (fixture.closed and socket_closed and workspace_empty):
        raise RuntimeError("fixture-teardown-incomplete")
    return {
        "closed": fixture.closed,
        "socketClosed": socket_closed,
        "workspaceEmpty": workspace_empty,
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


def _wire_fields(record: dict, *fields: str) -> dict:
    """Retain only explicitly named fixture fields, never request headers or credentials."""
    return {field: record[field] for field in fields}


def _single_put(log: list[dict]) -> dict:
    (put,) = (entry for entry in log if entry["method"] == "PUT")
    return put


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
            takeover_err = _expect_refusal(lambda: publisher.takeover("writer-1"))
            steps.append(
                {
                    "label": "missing-head-before-genesis",
                    "kind": "refusal",
                    "prefix": prefix,
                    "observed": {"historyRefusal": history_err, "takeoverRefusal": takeover_err},
                    "decision": {"status": "refused", "reason": history_err, "horizon": -1, "epoch": 0},
                }
            )

            # 2. Genesis once on empty prefix
            fixture.clear_wire_log()
            genesis_ref = publisher.initialize()
            genesis_log = fixture.wire_log()
            genesis_put = next(e for e in genesis_log if e["method"] == "PUT")
            snap, dec = observer.observe(source_cuts)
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
            fixture.clear_wire_log()
            reinit_err = _expect_refusal(publisher.initialize)
            reinit_log = fixture.wire_log()
            snap, dec = observer.observe(source_cuts)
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
            fixture.clear_wire_log()
            with patch.object(socket, "create_connection", side_effect=AssertionError("unexpected-connection")) as connect:
                foreign_endpoint_err = _expect_refusal(
                    lambda: S3TargetScope(
                        endpoint="https://s3.fr-par.scw.cloud",
                        bucket=bucket,
                        prefix=prefix,
                        kms_key_ref=KMS_KEY_REF,
                    )
                )
                foreign_port_err = _expect_refusal(
                    lambda: writer.get(prefix + "head.json", endpoint=f"http://127.0.0.1:{fixture.port + 1}")
                )
                foreign_bucket_err = _expect_refusal(
                    lambda: writer.get(prefix + "head.json", bucket="foreign-bucket")
                )
                out_of_prefix_err = _expect_refusal(
                    lambda: writer.put_immutable("hx419/other/attempt/events/a.json", b"{}")
                )
                writer_head_err = _expect_refusal(
                    lambda: writer.put_immutable(prefix + "head.json", b"{}")
                )
                head_event_err = _expect_refusal(
                    lambda: head_client.put_head_genesis(b"{}", key=prefix + "events/a.json")
                )
                observer_put_err = _expect_refusal(lambda: ro_client.put(prefix + "events/a.json", b"{}"))
                observer_head_err = _expect_refusal(lambda: ro_client.put(prefix + "head.json", b"{}"))
                observer_del_err = _expect_refusal(lambda: ro_client.delete(prefix + "head.json"))

            # Direct server-side HTTP 403 capability checks (must not mutate store)
            headers = {
                "x-amz-checksum-sha256": genesis_put["checksumSha256"],
                "x-amz-storage-class": "STANDARD",
                "x-amz-server-side-encryption": "aws:kms",
                "x-amz-server-side-encryption-aws-kms-key-id": KMS_KEY_REF,
            }
            head_body = head_client.get(prefix + "head.json", version=genesis_ref["version"]).body
            http_checks = {
                "outOfPrefixGet": _raw_http_request(fixture, "GET", f"/{bucket}/hx419/other/run/head.json", role="read-only-observer"),
                "writerHeadPut": _raw_http_request(
                    fixture, "PUT", f"/{bucket}/{prefix}head.json", role="object-writer", body=head_body,
                    headers={**headers, "If-None-Match": "*"},
                ),
                "observerHeadPut": _raw_http_request(
                    fixture, "PUT", f"/{bucket}/{prefix}head.json", role="read-only-observer", body=head_body,
                    headers={**headers, "If-Match": genesis_put["etag"]},
                ),
                "headEventPut": _raw_http_request(fixture, "PUT", f"/{bucket}/{prefix}events/bad.json", role="head-publisher", body=b"{}"),
                "observerPut": _raw_http_request(fixture, "PUT", f"/{bucket}/{prefix}events/bad.json", role="read-only-observer", body=b"{}"),
                "observerDelete": _raw_http_request(fixture, "DELETE", f"/{bucket}/{prefix}head.json", role="read-only-observer"),
                "writerDelete": _raw_http_request(fixture, "DELETE", f"/{bucket}/{prefix}head.json", role="object-writer"),
                "headDelete": _raw_http_request(fixture, "DELETE", f"/{bucket}/{prefix}head.json", role="head-publisher"),
            }
            snap, dec = observer.observe(source_cuts)
            steps.append(
                {
                    "label": "isolation-and-roles",
                    "kind": "observation",
                    "prefix": prefix,
                    "preContactSocketsOpened": connect.call_count,
                    "preContactRefusals": {
                        "foreignEndpoint": foreign_endpoint_err,
                        "foreignPort": foreign_port_err,
                        "foreignBucket": foreign_bucket_err,
                        "outOfPrefix": out_of_prefix_err,
                        "writerHead": writer_head_err,
                        "headEvent": head_event_err,
                        "observerPut": observer_put_err,
                        "observerHeadPut": observer_head_err,
                        "observerDelete": observer_del_err,
                    },
                    "serverHttpStatuses": http_checks,
                    "snapshot": snap,
                    "decision": dec,
                }
            )

            # 5. Takeover to epoch 1 (writer-1)
            fixture.clear_wire_log()
            fence_1, _ = publisher.takeover("writer-1")
            takeover_1_log = fixture.wire_log()
            snap, dec = observer.observe(source_cuts)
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
            fixture.clear_wire_log()
            exporter_1 = S3Exporter(cut_fn, writer, publisher, fence_1, max_keys=LIST_MAX_KEYS)
            gen0_ref, head0_ref, _ = exporter_1.publish_next()
            cut0_log = fixture.wire_log()
            snap, dec = observer.observe(source_cuts)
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
            fixture.clear_wire_log()
            fixture.arm_fault(FaultRule(action="drop-after-commit", method="PUT", relative_key=first_new_rel))
            # The exact generation key depends on the new event version IDs.
            prev_head_ver, _ = publisher.history()[-1]
            ev0_key = event_object(prefix, new_keys[0])
            ev0_body = encode(cut1_records[new_keys[0]])
            ev0_ref = create_immutable(writer, writer, ev0_key, ev0_body, max_keys=LIST_MAX_KEYS)
            event_puts = [e for e in fixture.wire_log() if e["method"] == "PUT" and e["key"] == ev0_key]
            if len(event_puts) != 1 or event_puts[0].get("fault") != "drop-after-commit":
                raise RuntimeError("event-drop-unproven")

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

            fixture.clear_wire_log()
            fixture.arm_fault(FaultRule(action="drop-before-commit", method="PUT", relative_key=gen1_rel))
            gen1_uncertain_err = _expect_refusal(exporter_1.publish_next, exc_type=Uncertain)
            gen1_puts = _count_puts(fixture.wire_log(), key=gen1_key)
            snap, dec = observer.observe(source_cuts)
            steps.append(
                {
                    "label": "cut-1-lost-event-ack-and-lost-gen-before-commit",
                    "kind": "observation",
                    "prefix": prefix,
                    "lostEventAck": {
                        "key": ev0_key,
                        "reconciledRef": ev0_ref,
                        "putCount": len(event_puts),
                        "fault": event_puts[0]["fault"],
                        "committedVersionId": event_puts[0]["committedVersionId"],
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
                fence_2_val, head_2_ref = pub_2.takeover("writer-2")
                takeover_holder["fence"] = fence_2_val
                takeover_holder["headRef"] = head_2_ref

            fixture.clear_wire_log()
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
            dropped = [e for e in post_takeover_log if e["method"] == "PUT"
                       and e["key"] == prefix + "head.json" and e.get("fault") == "drop-after-commit"]
            if len(dropped) != 1 or dropped[0]["status"] is not None or dropped[0]["committedVersionId"] != head1_ref["version"]:
                raise RuntimeError("head-drop-unproven")
            snap, dec = observer.observe(source_cuts)
            steps.append(
                {
                    "label": "cut-1-restart-and-lost-head-ack-post-takeover",
                    "kind": "observation",
                    "prefix": prefix,
                    "reconciledCut1HeadRef": head1_ref,
                    "subsequentTakeoverFence": fence_2,
                    "subsequentTakeoverHeadRef": head_takeover_2_ref,
                    "headPutCountIncludingTakeover": head_puts_in_step,
                    "lostHeadAck": _wire_fields(
                        dropped[0], "key", "ifMatch", "fault", "status", "committedVersionId", "checksumSha256"
                    ),
                    "snapshot": snap,
                    "decision": dec,
                }
            )

            # 9. Stale writer (writer-1 at epoch 1), stale ETag CAS, and reused writer token refusals
            fixture.clear_wire_log()
            stale_exporter_err = _expect_refusal(exporter_r1.publish_next)
            current_head = publisher_r1.history()[-1][0]
            stale_etag_err = _expect_refusal(
                lambda: head_client.put_head_cas(encode({"stale": True}), if_match=genesis_put["etag"]),
                exc_type=Conflict,
            )
            reused_token_1_err = _expect_refusal(lambda: publisher_r1.takeover("writer-1"))
            reused_token_2_err = _expect_refusal(lambda: publisher_r1.takeover("writer-2"))
            stale_put = _single_put(fixture.wire_log())
            snap, dec = observer.observe(source_cuts)
            steps.append(
                {
                    "label": "stale-writer-and-token-reuse-refused",
                    "staleCas": {
                        **_wire_fields(stale_put, "key", "ifMatch", "status"),
                        "currentEtag": current_head.etag,
                    },
                    "kind": "observation",
                    "prefix": prefix,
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
            prepared_snapshot = observer.collect()
            # Discard local state completely before head CAS
            del exporter_w2a, publisher_w2a
            publisher_w2b = S3CheckpointPublisher(head_client, source_scope, max_keys=LIST_MAX_KEYS)
            exporter_w2b = S3Exporter(cut_fn, writer, publisher_w2b, fence_2, max_keys=LIST_MAX_KEYS)
            gen2_ref, head2_ref, _ = exporter_w2b.publish_next()
            if gen2_ref != prepared_gen2 or prepared_pred != gen1_ref:
                raise RuntimeError("restart-generation-changed")
            snap, dec = observer.observe(source_cuts)
            steps.append(
                {
                    "label": "cut-2-empty-state-restart-before-head-cas",
                    "preparedSnapshot": prepared_snapshot,
                    "preparedGenerationRef": prepared_gen2,
                    "preparedPredecessor": prepared_pred,
                    "kind": "observation",
                    "prefix": prefix,
                    "reconciledGenerationRef": gen2_ref,
                    "headRef": head2_ref,
                    "snapshot": snap,
                    "decision": dec,
                }
            )

            # 11. Empty-local-state restart #3: commit cut 3 head CAS, discard local state AFTER head CAS,
            #     fresh exporter/publisher recovers authoritative frontier from S3 and publishes cut 4!
            gen3_ref, head3_ref, _ = exporter_w2b.publish_next()
            snap3, dec3 = observer.observe(source_cuts)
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
            snap4, dec4 = observer.observe(source_cuts)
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
            older_snap, older_dec = observer.observe(source_cuts, override_head_version=head1_ref["version"])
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
    _, writer, head_client, ro_client = _make_clients(fixture)
    publisher = S3CheckpointPublisher(head_client, source_scope, max_keys=LIST_MAX_KEYS)
    observer = S3AuditObserver(ro_client, max_keys=LIST_MAX_KEYS)
    publisher.initialize()
    fence, _ = publisher.takeover("probe-writer")
    exporter = S3Exporter(_cut_provider(source_cuts), writer, publisher, fence, max_keys=LIST_MAX_KEYS)
    gen0_ref, head0_ref, _ = exporter.publish_next()
    base_snap, base_dec = observer.observe(source_cuts)
    return fixture, writer, head_client, ro_client, publisher, observer, exporter, fence, gen0_ref, head0_ref, base_snap, base_dec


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
        fixture, writer, _, _, _, observer, _, _, _, _, base_snap, _ = _seed_cut0_fixture(
            bucket, prefix, source_scope, source_cuts, ws
        )
        try:
            k0 = sorted(source_cuts[0]["records"])[0]
            ev_key = event_object(prefix, k0)
            ev_rel = ev_key.removeprefix(prefix)
            ev_body = encode(source_cuts[0]["records"][k0])
            fixture.clear_wire_log()
            fixture.arm_fault(FaultRule(action="conflict-409", method="PUT", relative_key=ev_rel))
            reconciled = create_immutable(writer, writer, ev_key, ev_body, max_keys=LIST_MAX_KEYS)
            match_log = fixture.wire_log()

            fixture.clear_wire_log()
            fixture.arm_fault(FaultRule(action="conflict-409", method="PUT", relative_key=ev_rel))
            mismatch_err = _expect_refusal(
                lambda: create_immutable(writer, writer, ev_key, encode({"tampered": True}), max_keys=LIST_MAX_KEYS)
            )
            mismatch_log = fixture.wire_log()
            after = observer.collect()
            if after != base_snap:
                raise RuntimeError("conflict-changed-inventory")
            probes.append(
                {
                    "label": "conflict-409-conditional",
                    "matchingRequest": _wire_fields(_single_put(match_log), "key", "checksumSha256"),
                    "mismatchRequest": _wire_fields(_single_put(mismatch_log), "key", "checksumSha256"),
                    "prefix": prefix,
                    "matchingStatus": next(e["status"] for e in match_log if e["method"] == "PUT"),
                    "matchingPutCount": _count_puts(match_log, key=ev_key),
                    "reconciledRef": reconciled,
                    "snapshot": after,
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
        fixture, writer, head_client, _, _, observer, _, _, _, _, base_snap, base_dec = _seed_cut0_fixture(
            bucket, prefix, source_scope, source_cuts, ws
        )
        try:
            k1 = sorted(set(source_cuts[1]["records"]) - set(source_cuts[0]["records"]))[0]
            ev1_key = event_object(prefix, k1)
            ev1_rel = ev1_key.removeprefix(prefix)
            ev1_body = encode(source_cuts[1]["records"][k1])
            dm_vid = fixture.inject_delete_marker(ev1_key)

            # (a) Injected 412 against delete marker -> fail closed with 0 new versions
            fixture.clear_wire_log()
            fixture.arm_fault(FaultRule(action="conflict-412", method="PUT", relative_key=ev1_rel))
            injected_412_err = _expect_refusal(
                lambda: create_immutable(writer, writer, ev1_key, ev1_body, max_keys=LIST_MAX_KEYS)
            )
            injected_log = fixture.wire_log()
            versions_after_412 = writer.inventory(for_key=ev1_key, max_keys=LIST_MAX_KEYS)

            # (b) Natural S3 200 over delete marker -> require_unique_version fails closed
            fixture.clear_wire_log()
            natural_200_err = _expect_refusal(
                lambda: create_immutable(writer, writer, ev1_key, ev1_body, max_keys=LIST_MAX_KEYS)
            )
            natural_log = fixture.wire_log()

            # (c) head.json If-Match 412 against a delete marker -> fails closed without new version
            head_latest = head_client.get(prefix + "head.json")
            assert head_latest is not None
            head_dm_vid = fixture.inject_delete_marker(prefix + "head.json")
            fixture.clear_wire_log()
            head_dm_err = _expect_refusal(
                lambda: head_client.put_head_cas(encode({"afterDm": True}), if_match=head_latest.etag),
                exc_type=Conflict,
            )
            head_dm_log = fixture.wire_log()

            snap, dec = observer.observe(source_cuts)
            probes.append(
                {
                    "label": "conflict-delete-marker-and-pagination",
                    "prefix": prefix,
                    "baselineSnapshot": base_snap,
                    "baselineDecision": base_dec,
                    "deleteMarkerVersionId": dm_vid,
                    "headDeleteMarkerVersionId": head_dm_vid,
                    "putConflictStatus": next(e["status"] for e in injected_log if e["method"] == "PUT"),
                    "putCount": _count_puts(injected_log, key=ev1_key),
                    "putRefusal": injected_412_err,
                    "versionsAfterInjected412": len(versions_after_412),
                    "inventoryAfterInjected412": versions_after_412,
                    "natural200Receipt": _wire_fields(_single_put(natural_log), "key", "versionId", "checksumSha256"),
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
            fixture.clear_wire_log()
            fixture.arm_fault(FaultRule(action="drop-before-commit", method="PUT", relative_key="head.json"))
            head_uncertain_err = _expect_refusal(
                lambda: publisher.publish(fence, pred, gen1_ref, cut_provider=_cut_provider(source_cuts)),
                exc_type=Uncertain,
            )
            head_log = fixture.wire_log()
            snap, dec = observer.observe(source_cuts)
            probes.append(
                {
                    "label": "lost-head-ack-before-commit",
                    "prefix": prefix,
                    "baselineSnapshot": base_snap,
                    "baselineDecision": base_dec,
                    "headPutCount": _count_puts(head_log, key=prefix + "head.json"),
                    "headRefusal": head_uncertain_err,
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
            _, writer, _, _ = _make_clients(fixture)
            fixture.arm_fault(FaultRule(action="bad-version-id", method="PUT", relative_key="events/empty-vid.json", value=""))
            empty_err = _expect_refusal(lambda: writer.put_immutable(prefix + "events/empty-vid.json", encode({"a": 1})))
            fixture.arm_fault(FaultRule(action="bad-version-id", method="PUT", relative_key="events/null-vid.json", value="null"))
            null_err = _expect_refusal(lambda: writer.put_immutable(prefix + "events/null-vid.json", encode({"a": 2})))
            receipts = [
                _wire_fields(e, "key", "versionId", "status")
                for e in fixture.wire_log() if e["method"] == "PUT"
            ]
            probes.append(
                {
                    "label": "empty-and-null-version-id",
                    "receipts": receipts,
                    "prefix": prefix,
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
        fixture, _, _, _, _, observer, _, _, _, _, base_snap, base_dec = _seed_cut0_fixture(
            bucket, prefix, source_scope, source_cuts, ws
        )
        try:
            fixture.clear_wire_log()
            fixture.arm_fault(FaultRule(action="truncate-list", method="GET"))
            failure, decision = observer.observe(source_cuts)
            (page,) = (e for e in fixture.wire_log() if e["method"] == "LIST_VERSIONS")
            probes.append(
                {
                    "label": "truncated-list-scan",
                    "prefix": prefix,
                    "baselineSnapshot": base_snap,
                    "baselineDecision": base_dec,
                    "page": _wire_fields(
                        page, "prefix", "maxKeys", "keyMarker", "versionIdMarker", "isTruncated",
                        "nextKeyMarker", "nextVersionIdMarker", "entries",
                    ),
                    "refusal": failure["collectionRefused"],
                    "decision": decision,
                }
            )
        finally:
            teardowns.append(_assert_teardown(fixture, ws))

    # Probe 6: Wrong VersionId referenced by generation/head (publisher + observer fail closed)
    with tempfile.TemporaryDirectory(prefix="hx433-p6-") as tmp:
        ws = Path(tmp)
        fixture, writer, _, _, publisher, observer, _, fence, gen0_ref, head0_ref, base_snap, base_dec = _seed_cut0_fixture(
            bucket, prefix, source_scope, source_cuts, ws
        )
        try:
            prior_gen0 = adapter.read_generation(writer, prefix, gen0_ref, max_keys=LIST_MAX_KEYS)
            bad_members = dict(prior_gen0["members"])
            for k in sorted(set(source_cuts[1]["records"]) - set(source_cuts[0]["records"])):
                ref = create_immutable(writer, writer, event_object(prefix, k), encode(source_cuts[1]["records"][k]), max_keys=LIST_MAX_KEYS)
                bad_members[k] = {**ref, "version": "v999999-wrong"}
            bad_gen_body = encode(
                {
                    "preparedAt": head0_ref,
                    "fence": fence,
                    "predecessor": gen0_ref,
                    "cut": source_cuts[1]["cut"],
                    "members": bad_members,
                }
            )
            bad_gen_ref = create_immutable(writer, writer, generation_object(prefix, bad_gen_body), bad_gen_body, max_keys=LIST_MAX_KEYS)
            pub_err = _expect_refusal(
                lambda: publisher.publish(fence, gen0_ref, bad_gen_ref, cut_provider=_cut_provider(source_cuts))
            )
            snap, dec = observer.observe(source_cuts)
            probes.append(
                {
                    "label": "tampered-wrong-version-id",
                    "prefix": prefix,
                    "baselineSnapshot": base_snap,
                    "baselineDecision": base_dec,
                    "publisherRefusal": pub_err,
                    "snapshot": snap,
                    "decision": dec,
                }
            )
        finally:
            teardowns.append(_assert_teardown(fixture, ws))

    # Probe 7: Mismatched SHA-256 readback & tampered exact body
    with tempfile.TemporaryDirectory(prefix="hx433-p7-") as tmp:
        ws = Path(tmp)
        fixture, writer, _, _, publisher, observer, _, fence, gen0_ref, head0_ref, base_snap, base_dec = _seed_cut0_fixture(
            bucket, prefix, source_scope, source_cuts, ws
        )
        try:
            k0 = sorted(source_cuts[0]["records"])[0]
            ev0_rel = f"events/{k0}.json"
            fixture.clear_wire_log()
            fixture.arm_fault(FaultRule(action="corrupt-readback-body", method="GET", relative_key=ev0_rel))
            original = next(row for row in base_snap["inventory"] if row["key"] == prefix + ev0_rel)
            wire_checksum_err = _expect_refusal(lambda: writer.get(prefix + ev0_rel, version=original["version"]))
            (corrupt_get,) = fixture.wire_log()

            # Also build a generation referencing a mismatched SHA-256 for a real VersionId
            prior_gen0 = adapter.read_generation(writer, prefix, gen0_ref, max_keys=LIST_MAX_KEYS)
            bad_members = dict(prior_gen0["members"])
            bad_members[k0] = {**bad_members[k0], "sha256": "0" * 64}
            for k in sorted(set(source_cuts[1]["records"]) - set(source_cuts[0]["records"])):
                bad_members[k] = create_immutable(writer, writer, event_object(prefix, k), encode(source_cuts[1]["records"][k]), max_keys=LIST_MAX_KEYS)
            bad_gen_body = encode(
                {
                    "preparedAt": head0_ref,
                    "fence": fence,
                    "predecessor": gen0_ref,
                    "cut": source_cuts[1]["cut"],
                    "members": bad_members,
                }
            )
            bad_gen_ref = create_immutable(writer, writer, generation_object(prefix, bad_gen_body), bad_gen_body, max_keys=LIST_MAX_KEYS)
            pub_err = _expect_refusal(
                lambda: publisher.publish(fence, gen0_ref, bad_gen_ref, cut_provider=_cut_provider(source_cuts))
            )
            snap, dec = observer.observe(source_cuts)
            probes.append(
                {
                    "label": "tampered-sha256-mismatch",
                    "prefix": prefix,
                    "baselineSnapshot": base_snap,
                    "baselineDecision": base_dec,
                    "wireReadbackRefusal": wire_checksum_err,
                    "corruptGet": _wire_fields(corrupt_get, "key", "versionId", "checksumSha256", "bodySha256"),
                    "publisherRefusal": pub_err,
                    "snapshot": snap,
                    "decision": dec,
                }
            )
        finally:
            teardowns.append(_assert_teardown(fixture, ws))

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
            snap, dec = observer.observe(source_cuts)
            probes.append(
                {
                    "label": "tampered-non-unique-version",
                    "prefix": prefix,
                    "baselineSnapshot": base_snap,
                    "baselineDecision": base_dec,
                    "publisherRefusal": pub_err,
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
            snap, dec = observer.observe(source_cuts)
            probes.append(
                {
                    "label": "tampered-unexplained-extra-object",
                    "prefix": prefix,
                    "baselineSnapshot": base_snap,
                    "baselineDecision": base_dec,
                    "rogueKey": rogue_key,
                    "publisherRefusal": pub_err,
                    "snapshot": snap,
                    "decision": dec,
                }
            )
        finally:
            teardowns.append(_assert_teardown(fixture, ws))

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
    return {
        "schema": CAPTURE_SCHEMA,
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
            "survivingFiles": sum(0 if item["workspaceEmpty"] else 1 for item in all_teardowns),
            "allTempScoped": all(item["workspaceTempScoped"] for item in all_teardowns),
        },
    }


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
