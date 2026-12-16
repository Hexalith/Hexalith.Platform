"""Generated keys and deterministic time for the offline audit and registry tests."""

from datetime import timedelta
import os
from pathlib import Path
import tempfile

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

import signed_audit as proof
from audit_model import candidate, digest, prep
from test_audit_model import fixture, timestamp


def at(seconds):
    return prep.parse_utc(timestamp(seconds))


def version(raw, written, name):
    return {"version": name, "readbackVersion": name, "sha256": prep.sha(raw),
            "readbackSha256": prep.sha(raw), "bytes": len(raw), "mode": "COMPLIANCE", "encrypted": True,
            "writtenAtUtc": timestamp(written), "retainUntilUtc": timestamp(written + 2592000)}


class Fixture:
    def __init__(self, case):
        root = os.environ.get("TMPDIR")
        if not root or any(os.environ.get(name) != root for name in ("TMP", "TEMP")):
            raise RuntimeError("Run signing tests with run-with-temp")
        workspace = case.enterContext(tempfile.TemporaryDirectory(dir=root))
        self.keys = {}
        signers = {}
        for role in ("request-source", "protected-observer", "control-source", "audit-custody", "audit-reader"):
            private = Ed25519PrivateKey.generate()
            path = Path(workspace) / (role + ".key")
            with os.fdopen(
                os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "wb"
            ) as output:
                output.write(private.private_bytes_raw())
            self.keys[role] = path
            signers[role] = proof.Signer(role, "fixture-domain-" + role, private.public_key().public_bytes_raw(),
                                        at(-10), at(75))
        self.run = fixture()
        self.ids = {r["txid"]: "protected-" + r["txid"] for rows in self.run["evidence"].values()
                    for r in rows["operations"]}
        self.pins = proof.Pins(
            self.run["scope_pin"], "fixture-target-uid",
            tuple(proof.Stream(name, "partition-" + name, 5, 23, digest("anchor-" + name), signers[role])
                  for name, role in zip(proof.legacy.STREAMS,
                                        ("request-source", "protected-observer", "control-source"), strict=True)),
            signers["audit-custody"], tuple(self.ids.items()), "fixture-independent-audit",
            signers["audit-reader"], "fixture-audit-version",
            (at(69),), timedelta(seconds=4), timedelta(seconds=1))
        self.challenges = {}
        for phase, finish in (("primary", 30), ("seal", 60)):
            self.challenges[phase] = {}
            for stream in self.pins.source_streams:
                cutoff = 65 if phase == "seal" and stream.name == "policy" else finish
                self.challenges[phase][stream.name] = proof.Challenge(
                    f"nonce-{phase}-{stream.name}", at(cutoff - 1), at(cutoff))
        self.proofs = self.build()
        self.clock = proof.Clock(at(67))
        self.audit_version = self.audit_record()

    def sign(self, role, purpose, payload):
        key = Ed25519PrivateKey.from_private_bytes(self.keys[role].read_bytes())
        return {"payload": payload, "signature": key.sign(proof.signing_bytes(role, purpose, payload)).hex()}

    def build(self, changes=None):
        changes = changes or {}
        result = {}
        position = {s.name: (s.position, s.head) for s in self.pins.source_streams}
        for phase in proof.legacy.PHASES:
            result[phase] = {}
            rows = self.run["evidence"][phase]
            ops = {row["txid"]: {**row, "protectedId": self.ids.get(row["txid"], "unknown-id")}
                   for row in rows["operations"]}
            for stream in self.pins.source_streams:
                name = stream.name
                challenge = self.challenges[phase][name]
                previous = position[name]
                records = [] if name == "policy" else [
                    proof.object_record(row, name, ops[row["txid"]], self.run["scope"]["generation"])
                    for row in rows[name]]
                records = [{"position": index, "record": record}
                           for index, record in enumerate(records, previous[0] + 1)]
                if (phase, name) in changes:
                    changes[phase, name](records)
                begin = prep.parse_utc(self.run["scope"]["intervals"][phase][0])
                closed = challenge.through
                payload = proof.cutoff_payload(proof.scope_binding(self.run, self.pins), stream, phase,
                                               challenge, begin, previous, records, closed)
                position[name] = payload["endPosition"], payload["endHead"]
                source = self.sign(stream.signer.role, "cutoff", payload)
                custody = proof.acknowledgement_payload(source, records, self.pins.audit_store,
                                                        closed + timedelta(seconds=1),
                                                        closed + timedelta(seconds=2))
                result[phase][name] = {
                    "source": source, "records": records, "custody": self.sign("audit-custody", "custody", custody)}
        return result

    def audit_record(self):
        raw = candidate.encoded({"store": self.pins.audit_store, "proofs": self.proofs})
        return self.sign("audit-reader", "audit-version-readback", {
            "scope": proof.scope_binding(self.run, self.pins), "store": self.pins.audit_store,
            "readAtUtc": timestamp(67), "versionRecord": version(raw, 67, self.pins.audit_version)})

    def verify(self):
        return proof.verify(self.run, self.pins, self.challenges, self.proofs, self.audit_version, self.clock)
