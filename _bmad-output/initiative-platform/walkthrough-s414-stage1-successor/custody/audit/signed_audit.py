"""Offline-only proof checks for a pinned, independently witnessed fixture source."""

from dataclasses import dataclass
from datetime import datetime, timedelta
import re
from uuid import uuid4

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

import audit_model as legacy
from audit_model import candidate, digest, prep, require, trust


@dataclass(frozen=True)
class Signer:
    role: str
    domain: str
    public_key: bytes
    valid_from: datetime
    expires: datetime


@dataclass(frozen=True)
class Stream:
    name: str
    partition: str
    epoch: int
    position: int
    head: str
    signer: Signer


@dataclass(frozen=True)
class Challenge:
    nonce: str
    issued: datetime
    through: datetime


@dataclass(frozen=True)
class Pins:
    scope: str
    target: str
    source_streams: tuple[Stream, ...]
    custody: Signer
    operation_ids: tuple[tuple[str, str], ...]
    audit_store: str
    audit_reader: Signer
    audit_version: str
    deadlines: tuple[datetime, ...]
    max_lag: timedelta
    max_uncertainty: timedelta


class Clock:
    def __init__(self, now, uncertainty=timedelta()):
        self._identity = uuid4().hex
        self.now = self.last = now
        self.uncertainty = uncertainty

    @property
    def identity(self):
        return self._identity

    def read(self, limit):
        require(timedelta() <= self.uncertainty <= limit and self.last <= self.now)
        self.last = self.now
        return self.now


class ControlContradiction(prep.Refusal):
    def __init__(self, phase, proof):
        super().__init__("authenticated control effects invalidate the fixture run")
        self.phase = phase
        self.proof = proof


def signing_bytes(role, purpose, payload):
    return candidate.encoded({"domain": "s414-fixture-v1", "role": role,
                              "purpose": purpose, "payload": payload})


def authenticate(envelope, signer, purpose, signed_at, latest):
    trust.fields(envelope, ("payload", "signature"))
    require(signer.valid_from <= signed_at <= latest < signer.expires)
    try:
        Ed25519PublicKey.from_public_bytes(signer.public_key).verify(
            bytes.fromhex(envelope["signature"]), signing_bytes(signer.role, purpose, envelope["payload"]))
    except (InvalidSignature, TypeError, ValueError):
        require(False)
    return envelope["payload"]


def deadline(run, pins):
    observed = prep.parse_utc(run["scope"]["intervals"]["primary"][0])
    signer_ends = [item.signer.expires for item in pins.source_streams] + [pins.custody.expires,
                                                                         pins.audit_reader.expires]
    return min(observed + timedelta(seconds=900), prep.parse_utc(run["scope"]["deadlineUtc"]),
               *pins.deadlines, *signer_ends)


def scope_binding(run, pins):
    scope = run["scope"]
    return {"scopeSha256": pins.scope, "run": scope["runId"], "target": pins.target,
            "policy": scope["policySha256"], "generation": scope["generation"]}


def advance(head, records):
    for record in records:
        head = digest({"previous": head, "record": record})
    return head


def cutoff_payload(binding, stream, phase, challenge, after, starting, records, closed):
    position, head = starting
    return {**binding, "phase": phase, "stream": stream.name, "partition": stream.partition,
            "epoch": stream.epoch, "nonce": challenge.nonce, "challengeAtUtc": prep.utc(challenge.issued),
            "fromUtc": prep.utc(after), "throughUtc": prep.utc(challenge.through),
            "startPosition": position, "startHead": head, "endPosition": position + len(records),
            "endHead": advance(head, records), "eventCount": len(records), "eventsSha256": digest(records),
            "closedAtUtc": prep.utc(closed), "drainedThroughCutoff": True}


def acknowledgement_payload(cutoff, records, store, received, durable):
    return {"cutoffSha256": digest(cutoff), "eventsSha256": digest(records),
            "eventCount": len(records), "store": store, "receivedAtUtc": prep.utc(received),
            "durableAtUtc": prep.utc(durable)}


def verify_cutoff(proof, run, pins, stream, phase, challenge, after, starting, clock):
    trust.fields(proof, ("source", "records", "custody"))
    source, records, custody = proof["source"], proof["records"], proof["custody"]
    trust.fields(source, ("payload", "signature"))
    trust.fields(custody, ("payload", "signature"))
    require(type(records) is list)
    try:
        closed = prep.parse_utc(source["payload"]["closedAtUtc"])
        received = prep.parse_utc(custody["payload"]["receivedAtUtc"])
        durable = prep.parse_utc(custody["payload"]["durableAtUtc"])
    except (TypeError, KeyError):
        require(False)
    now = clock.read(pins.max_uncertainty)
    require(after <= challenge.issued <= challenge.through <= closed <= received <= durable <= now)
    require(durable - challenge.through + clock.uncertainty <= pins.max_lag)
    require(now + clock.uncertainty < deadline(run, pins))
    position, _ = starting
    last = after
    for index, event in enumerate(records, position + 1):
        trust.fields(event, ("position", "record"))
        require(isinstance(event["record"], dict))
        when = prep.parse_utc(event["record"].get("atUtc"))
        require(type(event["position"]) is int and index == event["position"]
                and after <= when < challenge.through and last <= when)
        last = when
    expected = cutoff_payload(scope_binding(run, pins), stream, phase, challenge, after, starting, records, closed)
    trust.matches(authenticate(source, stream.signer, "cutoff", closed, now), expected, "source cutoff mismatch")
    expected_ack = acknowledgement_payload(source, records, pins.audit_store, received, durable)
    trust.matches(authenticate(custody, pins.custody, "custody", durable, now),
                  expected_ack, "durable acknowledgement mismatch")
    return (expected["endPosition"], expected["endHead"]), durable


def object_record(row, stream, operation, scope_generation):
    # The protected identifier and provider transaction ID have different namespaces in the fixture.
    value = {"atUtc": row["atUtc"], "record": dict(row), "generation": scope_generation,
             "protectedId": operation["protectedId"]}
    if stream == "requests":
        value.update(authenticatedActor=operation["actor"], immutableVersion=operation["version"])
    if row["action"] == "PutObject":
        value["ifNoneMatch"] = "*"
    return value


def signed_transactions(events):
    transactions = {}
    for event in events:
        value = event["record"]
        row = value.get("record")
        require(isinstance(row, dict))
        txid = row.get("txid")
        require(trust.identifier(txid) and txid not in transactions)
        transactions[txid] = value
    return transactions


def check_legacy_transactions(run, phase):
    for name in ("requests", "operations"):
        rows = run["evidence"][phase][name]
        require(isinstance(rows, list))
        for row in rows:
            require(isinstance(row, dict) and trust.identifier(row.get("txid")))
        legacy.by_transaction(rows)


def check_request_join(events, run, phase, protected_ids, seen):
    """Match the signed authority record to independently pinned operation evidence."""
    records = run["evidence"][phase]
    operations = signed_transactions(events["operations"])
    for stream in ("requests", "operations"):
        require(len(events[stream]) == len(records[stream]))
        by_id = legacy.by_transaction(records[stream])
        for txid, value in signed_transactions(events[stream]).items():
            require(txid in by_id and txid in operations)
            op = operations[txid]
            protected_id = op.get("protectedId")
            require(trust.identifier(protected_id) and protected_id == protected_ids.get(txid))
            for field in ("actor", "version"):
                require(trust.identifier(op["record"].get(field)))
            trust.matches(value, object_record(by_id[txid], stream, {**op["record"], "protectedId": protected_id},
                                              run["scope"]["generation"]), "signed request join mismatch")
            if stream == "operations":
                require(protected_id not in seen)
                seen.add(protected_id)


def checked_sources(run, pins):
    require(run["scope_pin"] == pins.scope == digest(run["scope"]) and trust.identifier(pins.target))
    sources = {stream.name: stream for stream in pins.source_streams}
    trust.fields(sources, legacy.STREAMS)
    require(len(pins.source_streams) == len(sources) and pins.audit_store != run["scope"]["bucket"])
    roles = {"requests": "request-source", "operations": "protected-observer", "policy": "control-source"}
    require(all(sources[name].signer.role == role for name, role in roles.items())
            and pins.custody.role == "audit-custody" and pins.audit_reader.role == "audit-reader"
            and trust.identifier(pins.audit_version))
    require(timedelta() <= pins.max_uncertainty and timedelta() < pins.max_lag)
    signers = [stream.signer for stream in sources.values()] + [pins.custody, pins.audit_reader]
    for field in ("role", "domain", "public_key"):
        require(len({getattr(signer, field) for signer in signers}) == len(signers))
    for stream in sources.values():
        require(stream.position >= 0 and re.fullmatch(r"[a-f0-9]{64}", stream.head))
    return sources


def verify_phase(run, pins, challenges, proofs, phase, sources, heads, seen_nonces, seen_operations, clock):
    trust.fields(challenges, sources)
    trust.fields(proofs, sources)
    scope = run["scope"]
    start, end = map(prep.parse_utc, scope["intervals"][phase])
    for name, source in sources.items():
        challenge = challenges[name]
        cutoff = prep.parse_utc(scope["decisionAtUtc"]) if phase == "seal" and name == "policy" else end
        require(challenge.through == cutoff and trust.identifier(challenge.nonce)
                and challenge.nonce not in seen_nonces)
        seen_nonces.add(challenge.nonce)
        proof = proofs[name]
        heads[name], durable = verify_cutoff(proof, run, pins, source, phase, challenge,
                                             start, heads[name], clock)
        if name == "policy" and proof["records"]:
            raise ControlContradiction(phase, proof)
        if phase == "primary":
            require(durable <= prep.parse_utc(scope["witnessAtUtc"]))
            for path in ("inventory.json", "audit.json"):
                require(durable <= prep.parse_utc(run["versions"]["seal"][path]["writtenAtUtc"]))
    check_request_join({name: proof["records"] for name, proof in proofs.items()}, run, phase,
                       dict(pins.operation_ids), seen_operations)
    return digest(proofs)


def verify_primary(run, pins, challenges, proofs, clock):
    """Check primary evidence using the current clock before the closing deposits."""
    sources = checked_sources(run, pins)
    heads = {name: (source.position, source.head) for name, source in sources.items()}
    check_legacy_transactions(run, "primary")
    legacy.correlate(run["scope"], "primary", run["files"]["primary"], run["versions"]["primary"],
                     run["evidence"]["primary"], run["checkpoints"]["primary"], set())
    return verify_phase(run, pins, challenges, proofs, "primary", sources, heads, set(), set(), clock)


def verify(run, pins, challenges, proofs, audit_version, clock):
    """Validate the signed proof and retain the final control head for the disposition guard."""
    sources = checked_sources(run, pins)
    trust.fields(challenges, legacy.PHASES)
    trust.fields(proofs, legacy.PHASES)
    for phase in legacy.PHASES:
        check_legacy_transactions(run, phase)
    comparison = legacy.rehearse(**run)
    heads = {name: (source.position, source.head) for name, source in sources.items()}
    seen_nonces, seen_operations, phases = set(), set(), {}
    require(len(dict(pins.operation_ids)) == len(pins.operation_ids) == comparison["transactions"])
    for phase in legacy.PHASES:
        phases[phase] = verify_phase(run, pins, challenges[phase], proofs[phase], phase, sources,
                                     heads, seen_nonces, seen_operations, clock)
    scope = run["scope"]
    now = clock.read(pins.max_uncertainty)
    latest = max(prep.parse_utc(item["custody"]["payload"]["durableAtUtc"]) for item in proofs["seal"].values())
    audit_bytes = candidate.encoded({"store": pins.audit_store, "proofs": proofs})
    trust.fields(audit_version, ("payload", "signature"))
    readback = audit_version["payload"]
    trust.fields(readback, ("scope", "store", "readAtUtc", "versionRecord"))
    read_at = prep.parse_utc(readback["readAtUtc"])
    record = readback["versionRecord"]
    authenticate(audit_version, pins.audit_reader, "audit-version-readback", read_at, now)
    require(readback["scope"] == scope_binding(run, pins) and readback["store"] == pins.audit_store)
    require(isinstance(record, dict) and record.get("version") == pins.audit_version)
    require(prep.parse_utc(record.get("writtenAtUtc")) <= read_at <= now - clock.uncertainty)
    trust.check_versions({"proof": record}, {"proof": audit_bytes}, legacy.MINIMUM, latest,
                         read_at, now + clock.uncertainty)
    binding = {"phaseDigests": phases, "archiveSha256": comparison["bindingSha256"],
               "sealedVersions": run["versions"]["seal"], "auditStore": pins.audit_store,
               "auditVersion": audit_version, "scope": scope_binding(run, pins)}
    return {**comparison, "signedProofSha256": digest(binding), "controlHead": heads["policy"],
            "controlThroughUtc": scope["decisionAtUtc"], "primaryProofSha256": phases["primary"],
            "authorizationGranted": False,
            "liveAcceptance": False}
