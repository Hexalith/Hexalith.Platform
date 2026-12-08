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
import binascii
import datetime as dt
import hashlib
import json
import pathlib
import re
import subprocess
import tempfile
from typing import Any

DEFAULT_PRINCIPAL = "jpiquot@itaneo.com"
DEFAULT_PINNED_FP = "SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk"
DEFAULT_NAMESPACE = "hexalith-rancher-authority-ledger"
FORBIDDEN_GRANT_TOKENS = ("deputy", "admin", "owner", "superuser")
SSHSIG_KTYPE_RE = re.compile(r"^[A-Za-z0-9@._-]+$")


class AuthorityLineageError(Exception):
    """Raised when authority lineage verification fails closed."""


def _no_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, val in pairs:
        if key in out:
            raise AuthorityLineageError(f"duplicate-json-key:{key}")
        out[key] = val
    return out


def _parse_utc_timestamp(value: Any, code: str) -> dt.datetime:
    if not isinstance(value, str) or not value.strip():
        raise AuthorityLineageError(code)
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = dt.datetime.fromisoformat(text)
    except ValueError as exc:
        raise AuthorityLineageError(code) from exc
    if parsed.tzinfo is None:
        raise AuthorityLineageError(code)
    return parsed.astimezone(dt.timezone.utc)


def _read_file_bytes(path: pathlib.Path, label: str) -> bytes:
    try:
        return path.read_bytes()
    except OSError as exc:
        raise AuthorityLineageError(f"unreadable-file:{label}") from exc


def _read_sig_text(path: pathlib.Path, label: str) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise AuthorityLineageError(f"invalid-signature-file:{label}") from exc


def _reject_json_constant(value: str) -> Any:
    raise AuthorityLineageError(f"non-finite-json-constant:{value}")


def _load_json_object(raw_bytes: bytes, label: str) -> dict[str, Any]:
    try:
        obj = json.loads(
            raw_bytes.decode("utf-8"),
            object_pairs_hook=_no_duplicates,
            parse_constant=_reject_json_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise AuthorityLineageError(f"invalid-json:{label}") from exc
    if not isinstance(obj, dict):
        raise AuthorityLineageError(f"json-root-must-be-object:{label}")
    return obj


def _contains_forbidden_token(value: str) -> str | None:
    lowered = value.lower()
    for token in FORBIDDEN_GRANT_TOKENS:
        if token in lowered:
            return token
    return None


def canonical_bytes(obj: dict[str, Any]) -> bytes:
    return (json.dumps(obj, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def event_sha256(event: dict[str, Any]) -> str:
    return hashlib.sha256(canonical_bytes(event)).hexdigest()


def _extract_sshsig_pubkey(sig_text: str) -> tuple[str, str]:
    if not isinstance(sig_text, str):
        raise AuthorityLineageError("invalid-sshsig-text")
    lines = [
        line.strip()
        for line in sig_text.splitlines()
        if line.strip() and not line.startswith("-----")
    ]
    if not lines:
        raise AuthorityLineageError("empty-sshsig")
    try:
        blob = base64.b64decode("".join(lines), validate=True)
    except (binascii.Error, ValueError) as exc:
        raise AuthorityLineageError("invalid-sshsig-base64") from exc
    if len(blob) < 14 or blob[:6] != b"SSHSIG":
        raise AuthorityLineageError("invalid-sshsig-header")
    version = int.from_bytes(blob[6:10], "big")
    if version != 1:
        raise AuthorityLineageError(f"unsupported-sshsig-version:{version}")
    off = 10  # 6 bytes magic + 4 bytes uint32 version
    plen = int.from_bytes(blob[off : off + 4], "big")
    off += 4
    if plen < 4 or off + plen > len(blob):
        raise AuthorityLineageError("invalid-sshsig-pubkey-length")
    pub_blob = blob[off : off + plen]
    klen = int.from_bytes(pub_blob[0:4], "big")
    if klen < 1 or 4 + klen > len(pub_blob):
        raise AuthorityLineageError("invalid-sshsig-keytype-length")
    try:
        ktype = pub_blob[4 : 4 + klen].decode("ascii")
    except UnicodeDecodeError as exc:
        raise AuthorityLineageError("invalid-sshsig-keytype") from exc
    if not SSHSIG_KTYPE_RE.fullmatch(ktype):
        raise AuthorityLineageError("invalid-sshsig-keytype")
    pub_line = f"{ktype} {base64.b64encode(pub_blob).decode('ascii')}"
    try:
        proc = subprocess.run(
            ["ssh-keygen", "-lf", "-"],
            input=(pub_line + "\n").encode("ascii"),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=30,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise AuthorityLineageError("ssh-keygen-unavailable") from exc
    if proc.returncode != 0:
        raise AuthorityLineageError("invalid-sshsig-pubkey")
    out_lines = [ln for ln in proc.stdout.decode("ascii", errors="replace").splitlines() if ln.strip()]
    if len(out_lines) != 1:
        raise AuthorityLineageError("invalid-sshsig-fingerprint-output")
    parts = out_lines[0].split()
    if len(parts) < 2 or not parts[1].startswith("SHA256:"):
        raise AuthorityLineageError("invalid-sshsig-fingerprint-output")
    return pub_line, parts[1]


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
        try:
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
                timeout=30,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            raise AuthorityLineageError("signature-verification-tool-error") from exc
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
    if type(backup_cut_seq) is not int or backup_cut_seq < 1:
        raise AuthorityLineageError("invalid-backup-cut-seq")
    if not ledger_dir.is_dir():
        raise AuthorityLineageError("ledger-directory-missing")

    event_files = sorted(ledger_dir.glob("seq-*.json"))
    if not event_files:
        raise AuthorityLineageError("ledger-empty")

    prev_sha: str | None = None
    genesis_grant_id: str | None = None
    active_grants: dict[str, dict[str, Any]] = {}
    revoked_ids: set[str] = set()
    post_cut_revocations: list[str] = []
    verified_events: list[dict[str, Any]] = []

    for expected_seq, ev_path in enumerate(event_files, start=1):
        sig_path = ev_path.with_suffix(".json.sig")
        if not sig_path.is_file():
            raise AuthorityLineageError(f"missing-signature:{ev_path.name}")
        raw_bytes = _read_file_bytes(ev_path, ev_path.name)
        verify_detached_signature(
            raw_bytes,
            _read_sig_text(sig_path, sig_path.name),
            principal=principal,
            pinned_fp=pinned_fp,
            namespace=namespace,
        )
        ev = _load_json_object(raw_bytes, ev_path.name)
        seq_val = ev.get("seq")
        if type(seq_val) is not int or seq_val != expected_seq:
            raise AuthorityLineageError(f"sequence-gap:expected={expected_seq}:got={seq_val}")
        if ev.get("prevEventSha256") != prev_sha:
            raise AuthorityLineageError(
                f"predecessor-mismatch:seq={expected_seq}:expected={prev_sha}:got={ev.get('prevEventSha256')}"
            )
        ev_sha = hashlib.sha256(raw_bytes).hexdigest()
        ev_type = ev.get("eventType")
        if expected_seq == 1:
            if ev_type != "genesis-sole-admin":
                raise AuthorityLineageError("missing-genesis-sole-admin")
        elif ev_type == "genesis-sole-admin":
            raise AuthorityLineageError("unexpected-genesis-event")

        if ev_type == "genesis-sole-admin":
            if ev.get("deputyAuthorized") is not False:
                raise AuthorityLineageError("unauthorized-deputy-in-genesis")
            gid = ev.get("grantId")
            subject = ev.get("subject")
            if not isinstance(gid, str) or not gid.strip():
                raise AuthorityLineageError("invalid-genesis-grant-id")
            if not isinstance(subject, str) or not subject.strip():
                raise AuthorityLineageError("invalid-genesis-subject")
            if subject != principal:
                raise AuthorityLineageError("genesis-subject-principal-mismatch")
            g_scope = ev.get("scope")
            g_scope_items = [g_scope] if isinstance(g_scope, str) else g_scope
            if not isinstance(g_scope_items, list) or not g_scope_items or not all(
                isinstance(item, str) and bool(item.strip()) for item in g_scope_items
            ):
                raise AuthorityLineageError("invalid-genesis-scope")
            genesis_grant_id = gid
            active_grants[gid] = {
                "subject": subject,
                "scope": g_scope,
                "seq": expected_seq,
                "genesis": True,
            }
        elif ev_type == "grant":
            if ev.get("deputyAuthorized") not in (None, False):
                raise AuthorityLineageError("unauthorized-deputy-grant")
            role = ev.get("role")
            if role is not None:
                if not isinstance(role, str):
                    raise AuthorityLineageError("invalid-grant-role")
                bad_tok = _contains_forbidden_token(role)
                if bad_tok == "deputy":
                    raise AuthorityLineageError("unauthorized-deputy-grant")
                if bad_tok is not None:
                    raise AuthorityLineageError(f"unauthorized-privileged-grant-role:{role}")
            scope = ev.get("scope")
            scope_items = [scope] if isinstance(scope, str) else scope
            if not isinstance(scope_items, list) or not scope_items or not all(
                isinstance(item, str) and bool(item.strip()) for item in scope_items
            ):
                raise AuthorityLineageError("invalid-grant-scope")
            for item in scope_items:
                bad_tok = _contains_forbidden_token(item)
                if bad_tok == "deputy":
                    raise AuthorityLineageError("unauthorized-deputy-grant")
                if bad_tok is not None:
                    raise AuthorityLineageError(f"unauthorized-privileged-grant-scope:{item}")
            gid = ev.get("grantId")
            subject = ev.get("subject")
            if not isinstance(gid, str) or not gid.strip():
                raise AuthorityLineageError("invalid-grant-id")
            if not isinstance(subject, str) or not subject.strip():
                raise AuthorityLineageError("invalid-grant-subject")
            bad_subj_tok = _contains_forbidden_token(subject)
            if bad_subj_tok == "deputy":
                raise AuthorityLineageError("unauthorized-deputy-grant")
            if bad_subj_tok is not None:
                raise AuthorityLineageError(f"unauthorized-privileged-grant-subject:{subject}")
            if gid in revoked_ids:
                raise AuthorityLineageError(f"reused-revoked-grant-id:{gid}")
            if gid in active_grants:
                raise AuthorityLineageError(f"duplicate-active-grant-id:{gid}")
            active_grants[gid] = {
                "subject": subject,
                "scope": scope,
                "role": role,
                "seq": expected_seq,
                "genesis": False,
            }
        elif ev_type == "revoke":
            gid = ev.get("targetGrantId")
            if not isinstance(gid, str) or not gid.strip():
                raise AuthorityLineageError("invalid-revoke-target-grant-id")
            if gid == genesis_grant_id:
                raise AuthorityLineageError("cannot-revoke-sole-admin-genesis")
            if gid not in active_grants:
                raise AuthorityLineageError(f"unknown-or-already-revoked-grant-id:{gid}")
            active_grants.pop(gid)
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
    head_bytes = _read_file_bytes(head_path, head_path.name)
    verify_detached_signature(
        head_bytes,
        _read_sig_text(head_sig_path, head_sig_path.name),
        principal=principal,
        pinned_fp=pinned_fp,
        namespace=namespace,
    )
    head_obj = _load_json_object(head_bytes, "head.json")
    head_seq = head_obj.get("headSeq")
    if (
        type(head_seq) is not int
        or head_seq != len(verified_events)
        or head_obj.get("headEventSha256") != prev_sha
    ):
        raise AuthorityLineageError("head-mismatch-with-chain-tip")

    raw_head_ts = head_obj.get("headTimestampUtc")
    raw_recorded_ts = head_obj.get("recordedAtUtc")
    parsed_head_ts = (
        _parse_utc_timestamp(raw_head_ts, "invalid-head-timestamp")
        if raw_head_ts is not None
        else None
    )
    parsed_recorded_ts = (
        _parse_utc_timestamp(raw_recorded_ts, "invalid-head-timestamp")
        if raw_recorded_ts is not None
        else None
    )
    if (
        parsed_head_ts is not None
        and parsed_recorded_ts is not None
        and parsed_head_ts != parsed_recorded_ts
    ):
        raise AuthorityLineageError("conflicting-head-timestamps")
    if parsed_head_ts is None and parsed_recorded_ts is None:
        raise AuthorityLineageError("missing-head-timestamp")
    head_ts: str = (
        raw_head_ts.strip()
        if raw_head_ts is not None
        else raw_recorded_ts.strip()
    )

    actual_head_sha = hashlib.sha256(head_bytes).hexdigest()
    if actual_head_sha != expected_offsite_head_sha256:
        raise AuthorityLineageError(
            f"stale-or-conflicting-offsite-head:expected={expected_offsite_head_sha256}:got={actual_head_sha}"
        )

    if backup_cut_seq > len(verified_events):
        raise AuthorityLineageError("backup-cut-ahead-of-verified-lineage")

    deputy_present = any(
        not info.get("genesis")
        and (
            _contains_forbidden_token(str(info.get("role") or "")) is not None
            or _contains_forbidden_token(str(info.get("subject") or "")) is not None
            or any(
                _contains_forbidden_token(str(s)) is not None
                for s in (info["scope"] if isinstance(info.get("scope"), list) else [info.get("scope", "")])
            )
        )
        for info in active_grants.values()
    )
    if deputy_present:
        raise AuthorityLineageError("unauthorized-deputy-in-active-grants")

    non_genesis_active = sorted(
        gid for gid, info in active_grants.items() if not info.get("genesis")
    )
    result: dict[str, Any] = {
        "verified": True,
        "fencedPendingReconnectionApproval": True,
        "headSeq": head_seq,
        "headEventSha256": prev_sha,
        "signedHeadSha256": actual_head_sha,
        "backupCutSeq": backup_cut_seq,
        "verifiedEventCount": len(verified_events),
        "genesisGrantId": genesis_grant_id,
        "postCutRevocationsApplied": sorted(post_cut_revocations),
        "activeGrantIds": sorted(active_grants.keys()),
        "nonGenesisActiveGrantIds": non_genesis_active,
        "revokedGrantIds": sorted(revoked_ids),
        "deputyPresent": deputy_present,
    }
    if head_ts is not None:
        result["headTimestampUtc"] = head_ts
    return result
