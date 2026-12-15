#!/usr/bin/env python3
"""Offline December 8 key inventory. Local possession alone never establishes fencing."""

import argparse
import os
from pathlib import Path
import stat
import subprocess
import sys

import candidate
import staging_stage1_prep as prep
import staging_stage1_successor as successor


ORIGINAL_USERS = tuple("hexalith-staging-" + role for role in ("shared", "env", "app", "observer"))
ISSUANCE_NAMESPACE = "hexalith-s414-staging-client-csr-issuance"
DIRECTORY = "~/.config/hexalith-staging-foundation/"


def original_requests():
    ref = successor.EARLIER_AUTHORIZATIONS[0]
    path, raw = prep.verified_ref(ref)
    prep.verify_signature(raw, prep.regular(path.with_suffix(".json.sig")).read_bytes(), ISSUANCE_NAMESPACE)
    decision = prep.object_json(raw)
    receipt = successor.load_ref(successor.RETIRED_ISSUANCE, prep.ROOT)
    profile = decision["certificateProfile"]
    prep.require(decision["target"]["kubeSystemUid"] == receipt["kubeSystemUid"] == prep.CLUSTER_UID
                 and receipt["priorDecisionSha256"] == ref["sha256"]
                 and profile["custodyDirectory"] == DIRECTORY
                 and profile["directoryMode"] == "0700" and profile["fileMode"] == "0600",
                 "original target or custody contract mismatch")
    requests = {item["username"]: item for item in decision["requests"]}
    certs = {item["username"]: item for item in receipt["existingCsrs"]}
    prep.require(len(decision["requests"]) == len(receipt["existingCsrs"]) == len(ORIGINAL_USERS)
                 and requests.keys() == certs.keys() == set(ORIGINAL_USERS), "original credential set mismatch")
    for user in ORIGINAL_USERS:
        prep.require(requests[user]["name"] == certs[user]["name"]
                     and requests[user]["issuedCertificateFile"] == user + ".crt.pem",
                     "original request binding mismatch")
    return requests, certs


def check_mode(info, directory=False):
    correct_type = stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode) and info.st_nlink == 1
    prep.require(correct_type and info.st_uid == os.geteuid()
                 and stat.S_IMODE(info.st_mode) == (0o700 if directory else 0o600),
                 "custody ownership, type, link count or mode mismatch")


def public_digest(fd):
    # Pass the checked descriptor directly to OpenSSL. Never load a private key into Python.
    result = subprocess.run(
        ["/usr/bin/openssl", "pkey", "-passin", "pass:", "-pubout", "-outform", "DER"],
        stdin=fd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=10,
        env={"PATH": "/usr/bin:/bin", "LC_ALL": "C", "OPENSSL_CONF": "/dev/null"},
    )
    prep.require(result.returncode == 0 and result.stdout, "public key verification failed")
    return prep.sha(result.stdout)


def local_check(records):
    folder = prep.safe_path(Path(DIRECTORY).expanduser())
    directory = os.open(folder, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        check_mode(os.fstat(directory), directory=True)
        for record in records:
            user = record["username"]
            prep.require(user in ORIGINAL_USERS, "unexpected custody identity")
            name = user + ".key.pem"
            before = os.stat(name, dir_fd=directory, follow_symlinks=False)
            check_mode(before)
            fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_NOATIME, dir_fd=directory)
            try:
                opened = os.fstat(fd)
                check_mode(opened)
                prep.require(os.path.samestat(before, opened), "custody key changed")
                digest = public_digest(fd)
                after = os.stat(name, dir_fd=directory, follow_symlinks=False)
                prep.require(os.path.samestat(opened, after) and opened.st_ctime_ns == after.st_ctime_ns
                             and digest == record["publicKeySpkiDerSha256"], "custody key changed or mismatched")
            finally:
                os.close(fd)
            try:
                cert = os.stat(user + ".crt.pem", dir_fd=directory, follow_symlinks=False)
            except FileNotFoundError:
                present = False
            else:
                check_mode(cert)
                present = True
            record.update(keyPublicDigestMatchesOriginalRequest=True, authorizedCertificateFilePresent=present)
        prep.require(os.path.samestat(os.fstat(directory), folder.lstat()), "custody directory changed")
    finally:
        os.close(directory)


def inventory(check_local=False):
    requests, certs = original_requests()
    records = [{"username": user, "publicKeySpkiDerSha256": requests[user]["publicKeySpkiDerSha256"],
                "credentialPublicIdentitySha256": certs[user]["certificateDerSha256"],
                "notAfterUtc": certs[user]["notAfterUtc"]} for user in ORIGINAL_USERS]
    if check_local:
        local_check(records)
    return {"kind": "s414-original-credential-inventory-v1", "clusterUid": prep.CLUSTER_UID,
            "observedAtUtc": prep.utc(prep.utcnow()), "localFilesChecked": check_local,
            "issuanceDecision": successor.EARLIER_AUTHORIZATIONS[0], "issuanceReadback": successor.RETIRED_ISSUANCE,
            "credentials": records, "custodyVerified": False, "effectiveFenceVerified": False,
            "inventoryComplete": False, "independentObserverCustody": False, **successor.FLAGS}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-local-keys", action="store_true",
                        help="only with separate authorization, check the four original files offline")
    args = parser.parse_args(argv)
    try:
        result = inventory(args.check_local_keys)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, prep.Refusal, subprocess.SubprocessError):
        print("refused: original public evidence or local custody check failed", file=sys.stderr)
        return 2
    sys.stdout.buffer.write(candidate.encoded(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
