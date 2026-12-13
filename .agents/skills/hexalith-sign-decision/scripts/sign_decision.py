#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# ///
"""sign_decision — prepare unsigned Administrator decision JSON and verify OpenSSH signatures.

Subcommands:
  prepare  Read authorization.draft.json (or existing authorization.json with --refresh),
           verify pinned artifact and allowed-signers SHA-256 digests, set a fresh bounded
           UTC window, locate the local ~/.ssh/*.pub key matching pinnedSshKeyFingerprint
           (without reading private keys), write unsigned authorization.json, and emit one
           paste-safe single-line `ssh-keygen -Y sign` command per decision.
  verify   Verify detached OpenSSH signature (.sig) against pinned allowed-signers,
           confirm authorizationGranted=true, active UTC window, and unchanged artifact
           SHA-256 digests.

Exit codes: 0 with one JSON object on stdout; 1 with a one-line reason on stderr.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any


class ScriptError(Exception):
    """A failure the user can act on. Its message is the one line printed on exit."""


def _find_project_root(start: Path) -> Path:
    resolved = start.resolve()
    for candidate in (resolved, *resolved.parents):
        if (candidate / ".git").exists() or (candidate / "_bmad").is_dir():
            return candidate
    return resolved


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _require_regular_file(path: Path, label: str) -> None:
    if path.is_symlink() or not path.is_file():
        raise ScriptError(f"{label} must be a regular non-symlink file: {path}")


def _resolve_repo_file(project_root: Path, rel_path: str, label: str) -> Path:
    if not isinstance(rel_path, str) or not rel_path or rel_path.startswith("/"):
        raise ScriptError(f"{label} path must be repository-relative: {rel_path!r}")
    target = (project_root / rel_path).resolve()
    root_resolved = project_root.resolve()
    if root_resolved != target and root_resolved not in target.parents:
        raise ScriptError(f"{label} path escapes project root: {rel_path}")
    candidate = project_root / rel_path
    _require_regular_file(candidate, label)
    return candidate


def _parse_utc(raw: Any, label: str) -> datetime.datetime:
    if not isinstance(raw, str) or not raw.endswith("Z"):
        raise ScriptError(f"{label} must be an ISO-8601 UTC string ending in Z")
    try:
        dt = datetime.datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ScriptError(f"invalid {label}: {exc}") from exc
    if dt.tzinfo is None:
        raise ScriptError(f"{label} missing timezone")
    return dt.astimezone(datetime.timezone.utc)


def _iso_utc(dt: datetime.datetime) -> str:
    return dt.astimezone(datetime.timezone.utc).replace(microsecond=0).strftime("%Y-%m-%dT%H:%M:%SZ")


def _ssh_fingerprint_from_pub_file(pub_file: Path) -> str | None:
    proc = subprocess.run(
        ["ssh-keygen", "-lf", str(pub_file)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    if proc.returncode != 0:
        return None
    parts = proc.stdout.strip().split()
    return parts[1] if len(parts) >= 2 else None


def _ssh_fingerprint_from_key_text(key_text: str) -> str:
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".pub", delete=True) as fh:
        fh.write(key_text.strip() + "\n")
        fh.flush()
        fp = _ssh_fingerprint_from_pub_file(Path(fh.name))
    if not fp:
        raise ScriptError("unable to compute SSH key fingerprint from allowed-signers")
    return fp


def _parse_and_verify_allowed_signers(
    signers_file: Path,
    principal: str,
    namespace: str,
    pinned_fingerprint: str,
) -> str:
    _require_regular_file(signers_file, "allowed-signers")
    lines = [ln.strip() for ln in signers_file.read_text(encoding="utf-8").splitlines() if ln.strip() and not ln.lstrip().startswith("#")]
    if len(lines) != 1:
        raise ScriptError(f"allowed-signers must contain exactly one entry (found {len(lines)}): {signers_file}")
    parts = lines[0].split()
    if len(parts) < 4:
        raise ScriptError(f"malformed allowed-signers entry: {signers_file}")
    entry_principal = parts[0]
    if entry_principal != principal:
        raise ScriptError(f"allowed-signers principal mismatch: expected {principal!r}, found {entry_principal!r}")
    ns_token = parts[1]
    expected_ns_token = f'namespaces="{namespace}"'
    if ns_token != expected_ns_token:
        raise ScriptError(f"allowed-signers namespace mismatch: expected {expected_ns_token}, found {ns_token}")
    key_text = " ".join(parts[2:4])
    actual_fp = _ssh_fingerprint_from_key_text(key_text)
    if actual_fp != pinned_fingerprint:
        raise ScriptError(
            f"allowed-signers key fingerprint mismatch: expected {pinned_fingerprint}, found {actual_fp}"
        )
    return _sha256_file(signers_file)


def _verify_pinned_digests(doc: dict[str, Any], project_root: Path) -> int:
    verified = 0
    for section_name in ("artifacts", "prerequisiteEvidence"):
        section = doc.get(section_name)
        if not isinstance(section, dict):
            continue
        for item_name, item in section.items():
            if not isinstance(item, dict):
                continue
            rel_path = item.get("path")
            expected_sha = item.get("sha256")
            if rel_path is None and expected_sha is None:
                continue
            if not isinstance(rel_path, str) or not isinstance(expected_sha, str):
                raise ScriptError(f"{section_name}.{item_name} must provide string path and sha256")
            resolved = _resolve_repo_file(project_root, rel_path, f"{section_name}.{item_name}")
            actual_sha = _sha256_file(resolved)
            if actual_sha != expected_sha:
                raise ScriptError(
                    f"artifact SHA-256 mismatch for {rel_path}: expected {expected_sha}, got {actual_sha}"
                )
            verified += 1
    return verified


def _extract_signatory(doc: dict[str, Any], decision_dir: Path, project_root: Path) -> tuple[str, str, str, Path]:
    sig = doc.get("administratorSignatory")
    if not isinstance(sig, dict):
        raise ScriptError(f"missing administratorSignatory object in {decision_dir}")
    principal = sig.get("principal")
    namespace = sig.get("signatureNamespace")
    pinned_fp = sig.get("pinnedSshKeyFingerprint")
    if not isinstance(principal, str) or not principal:
        raise ScriptError(f"missing administratorSignatory.principal in {decision_dir}")
    if not isinstance(namespace, str) or not namespace:
        raise ScriptError(f"missing administratorSignatory.signatureNamespace in {decision_dir}")
    if not isinstance(pinned_fp, str) or not pinned_fp.startswith("SHA256:"):
        raise ScriptError(f"missing administratorSignatory.pinnedSshKeyFingerprint in {decision_dir}")

    signers_file = decision_dir / "allowed-signers"
    actual_signers_sha = _parse_and_verify_allowed_signers(signers_file, principal, namespace, pinned_fp)

    allowed_meta = sig.get("allowedSigners")
    if isinstance(allowed_meta, dict):
        expected_sha = allowed_meta.get("sha256")
        if isinstance(expected_sha, str) and expected_sha and actual_signers_sha != expected_sha:
            raise ScriptError(
                f"allowed-signers SHA-256 mismatch in {decision_dir}: expected {expected_sha}, got {actual_signers_sha}"
            )
        rel_signers = allowed_meta.get("path")
        if isinstance(rel_signers, str) and rel_signers:
            resolved_meta = _resolve_repo_file(project_root, rel_signers, "administratorSignatory.allowedSigners")
            if resolved_meta.resolve() != signers_file.resolve():
                raise ScriptError(f"allowedSigners.path does not point to {signers_file}")

    return principal, namespace, pinned_fp, signers_file


def _find_matching_ssh_key(ssh_dir: Path, pinned_fingerprint: str) -> str:
    if not ssh_dir.is_dir():
        raise ScriptError(
            f"SSH directory not found ({ssh_dir}); sign on the workstation holding {pinned_fingerprint}"
        )
    matches: list[Path] = []
    for pub_file in sorted(ssh_dir.glob("*.pub")):
        if pub_file.is_symlink() or not pub_file.is_file():
            continue
        if _ssh_fingerprint_from_pub_file(pub_file) == pinned_fingerprint:
            matches.append(pub_file)
    if not matches:
        raise ScriptError(
            f"no local SSH public key in {ssh_dir} matches {pinned_fingerprint}"
        )
    key_path = matches[0].with_suffix("")
    home = Path.home().resolve()
    try:
        rel_home = key_path.resolve().relative_to(home)
        return f"~/{rel_home.as_posix()}"
    except ValueError:
        return str(key_path)


def _format_arg(value: str) -> str:
    if value.startswith("~/"):
        suffix = value[2:]
        if all(ch.isalnum() or ch in "/._-@" for ch in suffix):
            return value
    if all(ch.isalnum() or ch in "/._-@" for ch in value):
        return value
    return shlex.quote(value)


def _build_signing_command(key_display: str, namespace: str, auth_display: str) -> str:
    cmd = f"ssh-keygen -Y sign -f {_format_arg(key_display)} -n {_format_arg(namespace)} {_format_arg(auth_display)}"
    if "\n" in cmd or "\r" in cmd:
        raise ScriptError("generated signing command unexpectedly contained a newline")
    return cmd


def _display_path(path: Path, project_root: Path) -> str:
    try:
        return path.resolve().relative_to(project_root.resolve()).as_posix()
    except ValueError:
        return str(path)


def prepare_decisions(
    decision_dirs: list[Path],
    *,
    window_hours: float,
    refresh: bool,
    ssh_dir: Path,
    project_root: Path,
    dry_run: bool = False,
    now: datetime.datetime | None = None,
) -> dict[str, Any]:
    if not (0 < window_hours <= 24):
        raise ScriptError("--window-hours must be > 0 and <= 24")

    start_dt = (now or datetime.datetime.now(datetime.timezone.utc)).astimezone(datetime.timezone.utc).replace(
        microsecond=0
    )
    end_dt = start_dt + datetime.timedelta(seconds=int(round(window_hours * 3600)))
    start_str = _iso_utc(start_dt)
    end_str = _iso_utc(end_dt)

    results: list[dict[str, Any]] = []
    for raw_dir in decision_dirs:
        decision_dir = raw_dir.resolve()
        if raw_dir.is_symlink() or not decision_dir.is_dir():
            raise ScriptError(f"decision directory must be a non-symlink directory: {raw_dir}")

        draft_path = decision_dir / "authorization.draft.json"
        auth_path = decision_dir / "authorization.json"
        sig_path = decision_dir / "authorization.json.sig"

        if refresh and auth_path.is_file() and not auth_path.is_symlink():
            source_path = auth_path
        elif draft_path.is_file() and not draft_path.is_symlink():
            source_path = draft_path
        else:
            raise ScriptError(f"missing authorization.draft.json in {raw_dir}")

        try:
            doc = json.loads(source_path.read_text(encoding="utf-8"))
        except ValueError as exc:
            raise ScriptError(f"invalid JSON in {source_path}: {exc}") from exc
        if not isinstance(doc, dict):
            raise ScriptError(f"expected JSON object in {source_path}")

        principal, namespace, pinned_fp, _ = _extract_signatory(doc, decision_dir, project_root)
        artifacts_verified = _verify_pinned_digests(doc, project_root)
        key_display = _find_matching_ssh_key(ssh_dir, pinned_fp)

        doc["status"] = "authorized-signed"
        doc["authorizationGranted"] = True
        doc["windowStartUtc"] = start_str
        doc["windowEndUtc"] = end_str

        if not dry_run:
            if auth_path.is_symlink():
                raise ScriptError(f"refusing to write through symlink: {auth_path}")
            auth_path.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
            if sig_path.exists() and not sig_path.is_symlink():
                sig_path.unlink()

        auth_display = _display_path(auth_path, project_root)
        signing_cmd = _build_signing_command(key_display, namespace, auth_display)
        results.append(
            {
                "decisionDir": _display_path(decision_dir, project_root),
                "decisionId": doc.get("decisionId"),
                "authorizationPath": auth_display,
                "principal": principal,
                "signatureNamespace": namespace,
                "pinnedSshKeyFingerprint": pinned_fp,
                "signingKeyPath": key_display,
                "windowStartUtc": start_str,
                "windowEndUtc": end_str,
                "artifactsVerified": artifacts_verified,
                "signingCommand": signing_cmd,
            }
        )

    return {
        "ok": True,
        "command": "prepare",
        "dryRun": dry_run,
        "decisions": results,
    }


def verify_decisions(
    decision_dirs: list[Path],
    *,
    project_root: Path,
    now: datetime.datetime | None = None,
) -> dict[str, Any]:
    now_dt = (now or datetime.datetime.now(datetime.timezone.utc)).astimezone(datetime.timezone.utc)
    results: list[dict[str, Any]] = []

    for raw_dir in decision_dirs:
        decision_dir = raw_dir.resolve()
        if raw_dir.is_symlink() or not decision_dir.is_dir():
            raise ScriptError(f"decision directory must be a non-symlink directory: {raw_dir}")

        auth_path = decision_dir / "authorization.json"
        sig_path = decision_dir / "authorization.json.sig"
        _require_regular_file(auth_path, "authorization.json")
        _require_regular_file(sig_path, "authorization.json.sig")

        auth_bytes = auth_path.read_bytes()
        try:
            doc = json.loads(auth_bytes.decode("utf-8"))
        except ValueError as exc:
            raise ScriptError(f"invalid JSON in {auth_path}: {exc}") from exc
        if not isinstance(doc, dict):
            raise ScriptError(f"expected JSON object in {auth_path}")

        principal, namespace, pinned_fp, signers_file = _extract_signatory(doc, decision_dir, project_root)

        proc = subprocess.run(
            [
                "ssh-keygen",
                "-Y",
                "verify",
                "-f",
                str(signers_file),
                "-I",
                principal,
                "-n",
                namespace,
                "-s",
                str(sig_path),
            ],
            input=auth_bytes,
            capture_output=True,
            check=False,
        )
        if proc.returncode != 0:
            raise ScriptError(f"OpenSSH signature verification failed for {_display_path(auth_path, project_root)}")

        if doc.get("authorizationGranted") is not True:
            raise ScriptError(f"authorizationGranted is not true in {_display_path(auth_path, project_root)}")
        status = str(doc.get("status", ""))
        if not status or status.startswith("draft"):
            raise ScriptError(f"authorization status is not executable ({status!r}) in {_display_path(auth_path, project_root)}")

        start_dt = _parse_utc(doc.get("windowStartUtc"), "windowStartUtc")
        end_dt = _parse_utc(doc.get("windowEndUtc"), "windowEndUtc")
        if end_dt <= start_dt:
            raise ScriptError(f"windowEndUtc must be after windowStartUtc in {_display_path(auth_path, project_root)}")
        if (end_dt - start_dt).total_seconds() > 86400:
            raise ScriptError(f"authorization window exceeds 24 hours in {_display_path(auth_path, project_root)}")
        if not (start_dt <= now_dt < end_dt):
            raise ScriptError(
                f"signing window expired or not yet active ({_iso_utc(start_dt)}..{_iso_utc(end_dt)}); run prepare --refresh"
            )

        artifacts_verified = _verify_pinned_digests(doc, project_root)
        results.append(
            {
                "decisionDir": _display_path(decision_dir, project_root),
                "decisionId": doc.get("decisionId"),
                "authorizationPath": _display_path(auth_path, project_root),
                "authorizationSha256": hashlib.sha256(auth_bytes).hexdigest(),
                "signatureSha256": _sha256_file(sig_path),
                "principal": principal,
                "signatureNamespace": namespace,
                "pinnedSshKeyFingerprint": pinned_fp,
                "signatureVerified": True,
                "authorizationGranted": True,
                "windowActive": True,
                "windowStartUtc": _iso_utc(start_dt),
                "windowEndUtc": _iso_utc(end_dt),
                "artifactsVerified": artifacts_verified,
            }
        )

    return {
        "ok": True,
        "command": "verify",
        "decisions": results,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_prep = sub.add_parser("prepare", help="Prepare unsigned authorization.json and emit single-line signing command(s).")
    p_prep.add_argument("decision_dirs", nargs="+", type=Path, help="Decision directory path(s).")
    p_prep.add_argument("--window-hours", type=float, default=2.0, help="UTC window length in hours (default: 2.0, max: 24).")
    p_prep.add_argument("--refresh", action="store_true", help="Refresh an expired window on an existing authorization.json.")
    p_prep.add_argument("--ssh-dir", type=Path, default=Path.home() / ".ssh", help="Directory containing *.pub SSH keys.")
    p_prep.add_argument("--project-root", type=Path, default=None, help="Repository root for pinned artifact checks.")
    p_prep.add_argument("--dry-run", action="store_true", help="Validate and emit commands without writing files.")

    p_ver = sub.add_parser("verify", help="Verify detached OpenSSH signature, window, and pinned digests.")
    p_ver.add_argument("decision_dirs", nargs="+", type=Path, help="Decision directory path(s).")
    p_ver.add_argument("--project-root", type=Path, default=None, help="Repository root for pinned artifact checks.")
    p_ver.add_argument("--now", default=None, help="Override UTC timestamp (ISO-8601 Z, testing only).")

    args = parser.parse_args(argv)
    try:
        project_root = (args.project_root or _find_project_root(Path.cwd())).resolve()
        if args.command == "prepare":
            result = prepare_decisions(
                args.decision_dirs,
                window_hours=args.window_hours,
                refresh=args.refresh,
                ssh_dir=args.ssh_dir,
                project_root=project_root,
                dry_run=args.dry_run,
            )
        else:
            now_dt = _parse_utc(args.now, "--now") if args.now else None
            result = verify_decisions(
                args.decision_dirs,
                project_root=project_root,
                now=now_dt,
            )
    except ScriptError as error:
        print(f"{parser.prog}: {error}", file=sys.stderr)
        return 1

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    if sys.platform == "win32":
        sys.stdout.reconfigure(encoding="utf-8", errors=getattr(sys.stdout, "errors", None) or "strict")
        sys.stderr.reconfigure(encoding="utf-8", errors=getattr(sys.stderr, "errors", None) or "strict")
    raise SystemExit(main())
