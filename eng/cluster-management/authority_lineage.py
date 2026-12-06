#!/usr/bin/env python3
"""Fail-closed Administrator-signed authority-lineage verifier for Story 4.28 (AC7, AC8).

Verifies:
1. Every grant/revocation event carries a valid detached SSH signature (SSHSIG)
   from the pinned Administrator principal and key fingerprint under the exact
   authority-ledger namespace.
2. Complete unbroken sequence (1..N) and predecessor SHA-256 hash lineage with
   zero gaps, zero forks, and zero tampering.
3. Independent off-site head matches the verified chain tip (prevents stale/split
   restored authority under primary source loss).
4. Post-cut revocations (events with seq > backupCutSeq) are applied before any
   authority is admitted, revoking stale/canary/manager/agent credentials.
5. Zero unauthorized deputies appear in the effective reconciled authority set.

Any verification failure returns fenced=True and admitted=False (fail-closed).
"""

from __future__ import annotations

import base64
import hashlib
import json
import pathlib
import subprocess
import tempfile
from typing import Any

DEFAULT_PRINCIPAL = "jpiquot@itaneo.com"
DEFAULT_PINNED_FP = "SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk"
DEFAULT_NAMESPACE = "hexalith-rancher-authority-ledger"


class AuthorityLineageError(Exception):
    """Raised when authority lineage verification fails closed."""


def canonical_bytes(obj: dict[str, Any]) -> bytes:
    return (json.dumps(obj, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def event_sha256(event: dict[str, Any]) -> str:
    return hashlib.sha256(canonical_bytes(event)).hexdigest()


def _extract_sshsig_pubkey(sig_text: str) -> tuple[str, str]:
    lines = [
        line.strip()
        for line in sig_text.splitlines()
        if line.strip() and not line.startswith("-----")
    ]
    blob = base64.b64decode("".join(lines))
    if blob[:6] != b"SSHSIG":
        raise AuthorityLineageError("invalid-sshsig-header")
    off = 10  # 6 bytes magic + 4 bytes uint32 version
    plen = int.from_bytes(blob[off : off + 4], "big")
    off += 4
    pub_blob = blob[off : off + plen]
    klen = int.from_bytes(pub_blob[0:4], "big")
    ktype = pub_blob[4 : 4 + klen].decode("ascii")
    pub_line = f"{ktype} {base64.b64encode(pub_blob).decode('ascii')}"
    fp = (
        subprocess.check_output(["ssh-keygen", "-lf", "-"], input=(pub_line + "\n").encode("ascii"))
        .decode("ascii")
        .split()[1]
    )
    return pub_line, fp


def verify_detached_signature(
    payload_bytes: bytes,
    sig_text: str,
    *,
    principal: str = DEFAULT_PRINCIPAL,
    pinned_fp: str = DEFAULT_PINNED_FP,
    namespace: str = DEFAULT_NAMESPACE,
) -> str:
    pub_line, fp = _extract_sshsig_pubkey(sig_text)
    if fp != pinned_fp:
        raise AuthorityLineageError(f"untrusted-signing-key:{fp}")
    with tempfile.TemporaryDirectory() as td:
        td_p = pathlib.Path(td)
        allowed = td_p / "allowed_signers"
        sig_file = td_p / "payload.sig"
        allowed.write_text(f"{principal} {pub_line}\n", encoding="utf-8")
        sig_file.write_text(sig_text, encoding="utf-8")
        proc = subprocess.run(
            [
                "ssh-keygen",
                "-Y",
                "verify",
                "-f",
                str(allowed),
                "-I",
                principal,
                "-n",
                namespace,
                "-s",
                str(sig_file),
            ],
            input=payload_bytes,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        if proc.returncode != 0:
            raise AuthorityLineageError("signature-verification-failed")
    return fp


def verify_and_reconcile_ledger(
    ledger_dir: pathlib.Path,
    *,
    expected_offsite_head_sha256: str,
    backup_cut_seq: int,
    principal: str = DEFAULT_PRINCIPAL,
    pinned_fp: str = DEFAULT_PINNED_FP,
    namespace: str = DEFAULT_NAMESPACE,
) -> dict[str, Any]:
    """Verify every signed event in ledger_dir against expected_offsite_head_sha256.

    Expects files named seq-0001.json + seq-0001.json.sig, seq-0002.json + ...
    plus head.json + head.json.sig.
    """
    if not ledger_dir.is_dir():
        raise AuthorityLineageError("ledger-directory-missing")

    event_files = sorted(ledger_dir.glob("seq-*.json"))
    if not event_files:
        raise AuthorityLineageError("ledger-empty")

    prev_sha: str | None = None
    active_grants: dict[str, dict[str, Any]] = {}
    revoked_ids: set[str] = set()
    post_cut_revocations: list[str] = []
    verified_events: list[dict[str, Any]] = []

    for expected_seq, ev_path in enumerate(event_files, start=1):
        sig_path = ev_path.with_suffix(".json.sig")
        if not sig_path.is_file():
            raise AuthorityLineageError(f"missing-signature:{ev_path.name}")
        raw_bytes = ev_path.read_bytes()
        verify_detached_signature(
            raw_bytes,
            sig_path.read_text(encoding="utf-8"),
            principal=principal,
            pinned_fp=pinned_fp,
            namespace=namespace,
        )
        ev = json.loads(raw_bytes.decode("utf-8"))
        if ev.get("seq") != expected_seq:
            raise AuthorityLineageError(f"sequence-gap:expected={expected_seq}:got={ev.get('seq')}")
        if ev.get("prevEventSha256") != prev_sha:
            raise AuthorityLineageError(
                f"predecessor-mismatch:seq={expected_seq}:expected={prev_sha}:got={ev.get('prevEventSha256')}"
            )
        ev_sha = hashlib.sha256(raw_bytes).hexdigest()
        ev_type = ev.get("eventType")
        if ev_type == "genesis-sole-admin":
            if ev.get("deputyAuthorized") is not False:
                raise AuthorityLineageError("unauthorized-deputy-in-genesis")
            active_grants[ev["grantId"]] = {
                "subject": ev["subject"],
                "scope": ev["scope"],
                "seq": expected_seq,
            }
        elif ev_type == "grant":
            if ev.get("role") == "deputy":
                raise AuthorityLineageError("unauthorized-deputy-grant")
            gid = ev["grantId"]
            if gid in revoked_ids:
                raise AuthorityLineageError(f"reused-revoked-grant-id:{gid}")
            active_grants[gid] = {
                "subject": ev["subject"],
                "scope": ev["scope"],
                "seq": expected_seq,
            }
        elif ev_type == "revoke":
            gid = ev["targetGrantId"]
            active_grants.pop(gid, None)
            revoked_ids.add(gid)
            if expected_seq > backup_cut_seq:
                post_cut_revocations.append(gid)
        else:
            raise AuthorityLineageError(f"unknown-event-type:{ev_type}")

        verified_events.append({"seq": expected_seq, "eventType": ev_type, "sha256": ev_sha})
        prev_sha = ev_sha

    head_path = ledger_dir / "head.json"
    head_sig_path = ledger_dir / "head.json.sig"
    if not head_path.is_file() or not head_sig_path.is_file():
        raise AuthorityLineageError("missing-signed-head")
    head_bytes = head_path.read_bytes()
    verify_detached_signature(
        head_bytes,
        head_sig_path.read_text(encoding="utf-8"),
        principal=principal,
        pinned_fp=pinned_fp,
        namespace=namespace,
    )
    head_obj = json.loads(head_bytes.decode("utf-8"))
    if head_obj.get("headSeq") != len(verified_events) or head_obj.get("headEventSha256") != prev_sha:
        raise AuthorityLineageError("head-mismatch-with-chain-tip")

    actual_head_sha = hashlib.sha256(head_bytes).hexdigest()
    if actual_head_sha != expected_offsite_head_sha256:
        raise AuthorityLineageError(
            f"stale-or-conflicting-offsite-head:expected={expected_offsite_head_sha256}:got={actual_head_sha}"
        )

    if backup_cut_seq > len(verified_events):
        raise AuthorityLineageError("backup-cut-ahead-of-verified-lineage")

    return {
        "verified": True,
        "fencedPendingReconnectionApproval": True,
        "headSeq": head_obj["headSeq"],
        "headEventSha256": prev_sha,
        "signedHeadSha256": actual_head_sha,
        "backupCutSeq": backup_cut_seq,
        "verifiedEventCount": len(verified_events),
        "postCutRevocationsApplied": sorted(post_cut_revocations),
        "activeGrantIds": sorted(active_grants.keys()),
        "revokedGrantIds": sorted(revoked_ids),
        "deputyPresent": False,
    }
