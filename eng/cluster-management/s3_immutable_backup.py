#!/usr/bin/env python3
"""Minimal zero-dependency AWS SigV4 HTTPS client for Scaleway S3 Object Lock.

Supports:
- check-bucket: HEAD bucket + GET object-lock configuration
- put: PUT object with Content-MD5, SHA-256, and >=30-day S3 Object Lock retention
- verify-readback: HEAD object (verify Object Lock retention >=30 days) + GET
  object to local path and verify exact SHA-256 match
"""

from __future__ import annotations

import argparse
import base64
import datetime
import hashlib
import hmac
import json
import os
import pathlib
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET


def _sign(key: bytes, msg: str) -> bytes:
    return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()


def _sigv4_headers(
    method: str,
    host: str,
    canonical_uri: str,
    canonical_query: str,
    payload_sha256: str,
    access_key: str,
    secret_key: str,
    region: str,
    extra_headers: dict[str, str] | None = None,
) -> dict[str, str]:
    now = datetime.datetime.now(datetime.timezone.utc)
    amz_date = now.strftime("%Y%m%dT%H%M%SZ")
    date_stamp = now.strftime("%Y%m%d")

    headers = {
        "host": host,
        "x-amz-content-sha256": payload_sha256,
        "x-amz-date": amz_date,
    }
    if extra_headers:
        for k, v in extra_headers.items():
            headers[k.lower()] = v

    sorted_keys = sorted(headers.keys())
    canonical_headers = "".join(f"{k}:{headers[k].strip()}\n" for k in sorted_keys)
    signed_headers = ";".join(sorted_keys)
    canonical_request = "\n".join(
        [method, canonical_uri, canonical_query, canonical_headers, signed_headers, payload_sha256]
    )
    credential_scope = f"{date_stamp}/{region}/s3/aws4_request"
    string_to_sign = "\n".join(
        [
            "AWS4-HMAC-SHA256",
            amz_date,
            credential_scope,
            hashlib.sha256(canonical_request.encode("utf-8")).hexdigest(),
        ]
    )
    k_date = _sign(("AWS4" + secret_key).encode("utf-8"), date_stamp)
    k_region = _sign(k_date, region)
    k_service = _sign(k_region, "s3")
    k_signing = _sign(k_service, "aws4_request")
    signature = hmac.new(k_signing, string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()

    out = {k: v for k, v in headers.items() if k != "host"}
    out["Authorization"] = (
        f"AWS4-HMAC-SHA256 Credential={access_key}/{credential_scope}, "
        f"SignedHeaders={signed_headers}, Signature={signature}"
    )
    return out


def _s3_request(
    method: str,
    endpoint: str,
    bucket: str,
    key: str,
    access_key: str,
    secret_key: str,
    region: str,
    query: str = "",
    body: bytes = b"",
    extra_headers: dict[str, str] | None = None,
    timeout: int = 120,
) -> tuple[int, dict[str, str], bytes]:
    parsed = urllib.parse.urlparse(endpoint)
    host = parsed.netloc
    path = f"/{bucket}" + (f"/{urllib.parse.quote(key.lstrip('/'), safe='/')}" if key else "")
    url = f"{parsed.scheme}://{host}{path}" + (f"?{query}" if query else "")
    payload_sha = hashlib.sha256(body).hexdigest()
    headers = _sigv4_headers(
        method, host, path, query, payload_sha, access_key, secret_key, region, extra_headers
    )
    req = urllib.request.Request(url, data=(body if method in ("PUT", "POST") else None), headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            resp_headers = {k.lower(): v for k, v in resp.headers.items()}
            return resp.status, resp_headers, resp.read()
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", "replace")
        raise RuntimeError(f"S3 {method} {path} failed HTTP {e.code}: {err_body[:400]}") from e


def _load_env(env_file: pathlib.Path) -> dict[str, str]:
    vals: dict[str, str] = {}
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" in line:
            k, v = line.split("=", 1)
            vals[k.strip()] = v.strip().strip('"').strip("'")
    return vals


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--env-file", default=str(pathlib.Path.home() / ".config/hexalith/rancher-mgmt-s3.env"))
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("check-bucket")

    p_put = sub.add_parser("put")
    p_put.add_argument("--key", required=True)
    p_put.add_argument("--file", required=True)
    p_put.add_argument("--retention-days", type=int, default=30)
    p_put.add_argument("--lock-mode", choices=["COMPLIANCE", "GOVERNANCE"], default="COMPLIANCE")

    p_ver = sub.add_parser("verify-readback")
    p_ver.add_argument("--key", required=True)
    p_ver.add_argument("--expected-sha256", required=True)
    p_ver.add_argument("--out-file", required=True)
    p_ver.add_argument("--min-retention-days", type=int, default=29)

    args = ap.parse_args()
    cfg = _load_env(pathlib.Path(args.env_file))
    endpoint = cfg.get("S3_ENDPOINT", "https://s3.fr-par.scw.cloud")
    region = cfg.get("S3_REGION", "fr-par")
    bucket = cfg.get("S3_BUCKET", "hexalith-rancher-mgmt-backups")
    ak = cfg["S3_ACCESS_KEY_ID"]
    sk = cfg["S3_SECRET_ACCESS_KEY"]

    if args.cmd == "check-bucket":
        st_head, _, _ = _s3_request("HEAD", endpoint, bucket, "", ak, sk, region)
        st_lock, _, xml_body = _s3_request("GET", endpoint, bucket, "", ak, sk, region, query="object-lock=")
        root = ET.fromstring(xml_body)
        ns = {"s3": "http://s3.amazonaws.com/doc/2006-03-01/"}
        enabled = root.findtext("s3:ObjectLockEnabled", default="", namespaces=ns) or root.findtext("ObjectLockEnabled", default="")
        print(json.dumps({"bucket": bucket, "region": region, "headHttp": st_head, "objectLockHttp": st_lock, "objectLockEnabled": enabled}))
        return 0

    if args.cmd == "put":
        assert args.retention_days >= 30, "Minimum 30-day immutable retention required"
        data = pathlib.Path(args.file).read_bytes()
        sha = hashlib.sha256(data).hexdigest()
        md5_b64 = base64.b64encode(hashlib.md5(data).digest()).decode("ascii")
        retain_until = (
            datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=args.retention_days)
        ).strftime("%Y-%m-%dT%H:%M:%SZ")
        extra = {
            "content-md5": md5_b64,
            "content-type": "application/octet-stream",
            "x-amz-object-lock-mode": args.lock_mode,
            "x-amz-object-lock-retain-until-date": retain_until,
        }
        st, hdrs, _ = _s3_request("PUT", endpoint, bucket, args.key, ak, sk, region, body=data, extra_headers=extra)
        print(
            json.dumps(
                {
                    "bucket": bucket,
                    "key": args.key,
                    "httpStatus": st,
                    "bytes": len(data),
                    "sha256": sha,
                    "versionId": hdrs.get("x-amz-version-id"),
                    "lockMode": args.lock_mode,
                    "retainUntilUtc": retain_until,
                }
            )
        )
        return 0

    if args.cmd == "verify-readback":
        st_h, hdrs, _ = _s3_request("HEAD", endpoint, bucket, args.key, ak, sk, region)
        lock_mode = hdrs.get("x-amz-object-lock-mode", "")
        retain_until = hdrs.get("x-amz-object-lock-retain-until-date", "")
        assert lock_mode in ("COMPLIANCE", "GOVERNANCE"), f"Object Lock missing on {args.key}: {lock_mode!r}"
        assert retain_until, f"RetainUntilDate missing on {args.key}"
        ru_dt = datetime.datetime.fromisoformat(retain_until.replace("Z", "+00:00"))
        delta_days = (ru_dt - datetime.datetime.now(datetime.timezone.utc)).total_seconds() / 86400.0
        assert delta_days >= args.min_retention_days, f"Retention too short: {delta_days:.2f}d"

        st_g, _, data = _s3_request("GET", endpoint, bucket, args.key, ak, sk, region)
        got_sha = hashlib.sha256(data).hexdigest()
        assert got_sha == args.expected_sha256, f"Readback SHA-256 mismatch: {got_sha} != {args.expected_sha256}"
        out_p = pathlib.Path(args.out_file)
        fd = os.open(str(out_p), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        print(
            json.dumps(
                {
                    "bucket": bucket,
                    "key": args.key,
                    "headHttp": st_h,
                    "getHttp": st_g,
                    "bytes": len(data),
                    "sha256": got_sha,
                    "lockMode": lock_mode,
                    "retainUntilUtc": retain_until,
                    "remainingRetentionDays": round(delta_days, 2),
                    "readbackMatched": True,
                }
            )
        )
        return 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
