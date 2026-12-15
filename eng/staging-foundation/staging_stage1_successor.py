#!/usr/bin/env python3
"""Collect and validate public Story 4.14 successor evidence. All results remain held."""

import argparse
from datetime import timedelta
import ipaddress
from pathlib import Path
import re
import subprocess
import sys
from uuid import uuid4

import candidate
import staging_stage1_collision_inventory as inventory
import staging_stage1_prep as prep

ROOT = prep.ROOT
FLAGS = {**inventory.FLAGS, "authorizationGranted": False, "namespaceCreationQualified": False}
TARGET_KIND = "s414-stage1-target-observation-v2"
PACKET_KIND = "s414-stage1-successor-packet-v1"
DECISION_NAMESPACE = "hexalith-s414-stage1-successor-access-bootstrap"
RBAC_VERSION = "rbac.authorization.k8s.io/v1"
STAGE1_OBJECTS = [
    {"apiVersion": RBAC_VERSION, "kind": kind, "name": name}
    for kind, name in sorted(prep.STAGE1_KEYS)
]
EVIDENCE_DIRECTORY = "_bmad-output/implementation-artifacts/evidence/epic-4/4-14"
EARLIER_ISSUANCES = (
    {"path": f"{EVIDENCE_DIRECTORY}/s414-op-certs-20261213-r3/issuance-readback.json",
     "sha256": "b14eb79b3facb79589407ec311fcc7ddcbcd1c87324569a3a6b2bf80f343935c"},
    {"path": f"{EVIDENCE_DIRECTORY}/s414-op-certs-20261213-r4/issuance-readback.json",
     "sha256": "0cbbb247d7ebb68770927f0796d0524365f86c2f877dfb5d0829980a91d1feeb"},
)
RETIRED_ISSUANCE = {"path": f"{EVIDENCE_DIRECTORY}/s414-issuance-readback-20261208t203133z/observation.json",
                    "sha256": "e10bef9194229d915ee887d55da9249889381add4b08ee09fcdfc362e37df901"}
EARLIER_AUTHORIZATIONS = (
    {"path": f"{EVIDENCE_DIRECTORY}/s414-issuance-20261208t201910z/authorization.json",
     "sha256": "49976cd78c4115ee389ce4831c65604530bfc59898a21fff42f334180ded00bb"},
    {"path": f"{EVIDENCE_DIRECTORY}/s414-qualification-20261212/authorization.json",
     "sha256": "f570fbd846f2439e8067887dacac2222dce9e2e23cce109f2ddaa5fb221e35fb"},
)
CERTIFICATE_DIGESTS = ("credentialPublicIdentitySha256", "csrPemSha256", "requestJsonSha256", "publicKeySpkiDerSha256")
CERTIFICATE_FIELDS = {"username", "groups", "csrName", "csrUid", "notBeforeUtc", "notAfterUtc", *CERTIFICATE_DIGESTS}


def source_refs(checkpoint, root):
    return {
        label: prep.repo_ref(path, root)
        for label, path in (
            ("successor", root / "eng/staging-foundation/staging_stage1_successor.py"),
            ("collisionCollector", root / "eng/staging-foundation/staging_stage1_collision_inventory.py"),
            ("nativeClient", root / prep.TOOL),
            ("candidate", root / "eng/staging-foundation/candidate.py"),
            ("checkpoint", root / prep.CHECKPOINT),
        )
    } | {"qualification": checkpoint["identities"]["qualificationEvidence"]}


def load_checkpoint(root):
    checkpoint = prep.object_json(prep.regular(root / prep.CHECKPOINT).read_bytes())
    _, qualification = prep.verified_ref(checkpoint["identities"]["qualificationEvidence"], root)
    return checkpoint, prep.object_json(qualification)


def load_ref(ref, root):
    _, raw = prep.verified_ref(ref, root)
    return prep.object_json(raw)


def is_held(document):
    return all(document.get(key) is value if value is False else document.get(key) == value
               for key, value in FLAGS.items())


def signed_evidence(ref, namespace, root):
    prep.require(isinstance(ref, dict) and set(ref) == {"attestation", "signature"}, "signed evidence and signature required")
    _, raw = prep.verified_ref(ref["attestation"], root)
    _, signature = prep.verified_ref(ref["signature"], root)
    prep.verify_signature(raw, signature, namespace)
    return prep.object_json(raw)


def verify_issuance(ref, use_at, valid_until, root):
    path, raw = prep.verified_ref(ref, root)
    issued = prep.object_json(raw)
    observed = prep.parse_utc(issued["observedAtUtc"])
    prep.require(observed <= use_at <= valid_until, "operational issuance readback is after its use")
    # Verify both the signed issuance scope and the signed artifact bytes at the
    # issuance readback time. A historical issuance can never refresh a target.
    _, _, _, _, signed_refs = prep.verify_authorization(path.parent, prep.OP_CERTS, root, now=observed)
    prep.require(signed_refs == issued["signedDecision"] and all(issued.get(k) == v for k, v in prep.FLAGS.items()),
                 "operational issuance decision binding or flags mismatch")
    certs = prep.issuance_receipt(ref, valid_until, root)
    prep.require(all(set(cert) == CERTIFICATE_FIELDS for cert in certs.values()),
                 "operational issuance certificate contains unexpected public fields")
    for field in ("csrUid", *CERTIFICATE_DIGESTS):
        values = {cert[field] for cert in certs.values()}
        prep.require(len(values) == len(prep.ROLES) and (field == "csrUid" or all(map(prep.sha256_field, values))),
                     "operational identities must have distinct CSR and credential metadata")
    return certs


def prior_credentials(qualification, current, root):
    known = {}
    retired = load_ref(RETIRED_ISSUANCE, root)["existingCsrs"]
    earlier_uids = {item["uid"] for item in retired}
    earlier_uids.update(item["csrUid"] for item in qualification["issuedIdentities"])
    earlier_keys = {request["publicKeySpkiDerSha256"] for ref in EARLIER_AUTHORIZATIONS
                    for request in load_ref(ref, root)["requests"]}
    for item in [*qualification["issuedIdentities"], *retired]:
        known[item["certificateDerSha256"]] = (item["username"], item["notAfterUtc"])
    for ref in EARLIER_ISSUANCES:
        record = load_ref(ref, root)
        for earlier in record["certificates"].values():
            earlier_uids.add(earlier["csrUid"])
            earlier_keys.add(earlier["publicKeySpkiDerSha256"])
            known[earlier["credentialPublicIdentitySha256"]] = (earlier["username"], earlier["notAfterUtc"])
    prep.require(all(cert["csrUid"] not in earlier_uids and cert["publicKeySpkiDerSha256"] not in earlier_keys
                     for cert in current.values()), "operational issuance reuses an earlier CSR UID or public key")
    return known


def verify_disposition(ref, issuance, certs, qualification, now, start, end, root):
    proof = load_ref(ref, root)
    prep.require(proof.get("kind") == "s414-stage1-prior-credential-disposition-v1"
                 and proof.get("clusterUid") == prep.CLUSTER_UID and proof.get("operationalIssuance") == issuance
                 and all(proof.get(key) is True for key in ("inventoryComplete", "custodyVerified", "independentObserverCustody")),
                 "earlier credentials or custody disposition is incomplete")
    verified, expires = (prep.parse_utc(proof[key]) for key in ("verifiedAtUtc", "expiresAtUtc"))
    issued = prep.parse_utc(load_ref(issuance, root)["observedAtUtc"])
    prep.require(issued <= verified <= now < end <= expires,
                 "earlier credential disposition does not cover the proposed window")
    known = prior_credentials(qualification, certs, root)
    fingerprints = {cert["credentialPublicIdentitySha256"] for cert in certs.values()}
    prep.require(isinstance(proof.get("credentials"), list), "earlier credential inventory required")
    accounted = {}
    for entry in proof["credentials"]:
        fingerprint = entry["credentialPublicIdentitySha256"]
        principal = entry["username"]
        expiry = entry["notAfterUtc"]
        prep.require(prep.sha256_field(fingerprint) and isinstance(principal, str) and principal
                     and fingerprint not in accounted and fingerprint not in fingerprints, "earlier credential identity overlaps or is invalid")
        cert_end = prep.parse_utc(expiry)
        if entry.get("disposition") == "expired":
            prep.require(cert_end <= min(verified, start) and entry.get("fenceEvidence") is None,
                         "earlier certificate expiry is unproven for the proposed window")
        else:
            prep.require(entry.get("disposition") == "fenced", "earlier certificate must have expired or been effectively fenced")
            fence = load_ref(entry.get("fenceEvidence"), root)
            prep.require(fence.get("clusterUid") == prep.CLUSTER_UID and fence.get("username") == principal
                         and fence.get("credentialPublicIdentitySha256") == fingerprint
                         and fence.get("effectiveFenceVerified") is True
                         and prep.parse_utc(fence["verifiedAtUtc"]) <= verified
                         and end <= prep.parse_utc(fence["expiresAtUtc"]),
                         "effective fence does not cover the earlier credential and window")
        accounted[fingerprint] = (principal, expiry)
    prep.require(known.items() <= accounted.items(), "disposition omits or changes known earlier credentials")
    return accounted


def check_collisions(collisions):
    requests = inventory.collision_requests()
    prep.require(isinstance(collisions, dict) and set(collisions) == set(requests), "exact 16-name collision inventory required")
    for key, request in requests.items():
        item = collisions[key]
        prep.require(isinstance(item, dict) and set(item) == {*request, "resourceVersion", "present"}
                     and all(item[field] == value for field, value in request.items()) and item["present"] is False,
                     "wrong typed collision request or absence evidence: " + key)
        revision = item["resourceVersion"]
        prep.require(isinstance(revision, str) and revision.isascii() and revision.isdecimal(),
                     "invalid collision resourceVersion: " + key)


def check_identity(identity):
    actor = identity["selfSubjectReview"]
    tls = identity["tls"]
    sans = tls["ipSans"]
    prep.require(set(identity) == {"kubeSystemUid", "selfSubjectReview", "tls"}
                 and set(actor) == {"username", "groups", "credentialPublicIdentitySha256"}
                 and set(tls) == {"ipSans", "tlsVersion", "serverCertificateDerSha256"}
                 and identity["kubeSystemUid"] == prep.CLUSTER_UID and actor["username"] == prep.ADMIN
                 and actor["groups"] == prep.GROUPS and prep.sha256_field(actor["credentialPublicIdentitySha256"])
                 and isinstance(sans, list) and prep.SERVER_IP in sans and len(sans) == len(set(sans))
                 and all(str(ipaddress.ip_address(san)) == san for san in sans)
                 and tls["tlsVersion"] in ("TLSv1.2", "TLSv1.3") and prep.sha256_field(tls["serverCertificateDerSha256"]),
                 "target, Administrator, or TLS identity mismatch")


def check_csr_inventory(csrs, certs, accounted, now):
    prep.require(isinstance(csrs, list), "operational CSR inventory required")
    names = {item["name"] for item in csrs}
    prep.require(len(names) == len(csrs), "duplicate operational CSR name")
    operational = {cert["csrName"] for cert in certs.values()}
    current = []
    for item in csrs:
        prep.require(prep.metadata({"metadata": item}, item["name"])["resourceVersion"].isascii()
                     and item["principal"] in prep.PRINCIPALS.values()
                     and isinstance(item["conditions"], list), "invalid staging CSR metadata")
        if item["name"] in operational:
            current.append(item)
        elif item.get("certificateDerSha256") is not None:
            fingerprint = item["certificateDerSha256"]
            end = item["certificateNotAfterUtc"]
            prep.require(prep.sha256_field(fingerprint) and accounted.get(fingerprint) == (item["principal"], end),
                         "missing disposition for an earlier staging certificate")
        else:
            prep.require(item.get("certificateNotAfterUtc") is None
                         and (set(item["conditions"]) & {"Denied", "Failed"}), "unexpected pending staging CSR")
    prep.verify_issued_csrs(current, certs, now)


def target_fields(observation, sources, qualification, certs, accounted, now):
    prep.require(observation.get("kind") == TARGET_KIND, "full successor target observation required")
    started, observed, expires = (prep.parse_utc(observation[key]) for key in ("startedAtUtc", "observedAtUtc", "expiresAtUtc"))
    prep.require(started <= observed <= now < expires <= started + prep.FRESHNESS, "successor target observation timing is stale or invalid")
    prep.require(observation.get("sources") == sources and re.fullmatch(r"[0-9a-f]{40}", observation["sourceRevision"]),
                 "successor target source binding mismatch")
    prep.require(observation["before"] == observation["after"] and observation["server"] == prep.SERVER
                 and observation["caPemSha256"] == prep.CA_SHA and observation["kubectl"] == prep.KUBECTL_PIN
                 and observation["serverVersion"] == inventory.SERVER_VERSION
                 and re.fullmatch(r"[a-zA-Z0-9_.@-]+", observation["context"])
                 and re.fullmatch(r"s414-[0-9a-f]{32}", observation["attemptId"]), "successor target or tool binding mismatch")
    check_identity(observation["before"])
    check_collisions(observation["collisions"])
    prep.require(set(observation["gatewayApiCrds"]) == set(prep.GATEWAY_CRDS)
                 and set(observation["storageControllerServiceAccounts"]) == set(prep.CONTROLLERS),
                 "successor Gateway or storage controller inventory is incomplete")
    for name, item in observation["gatewayApiCrds"].items():
        if item != "NotFound":
            prep.require(prep.metadata({"metadata": item}, name) == item, "Gateway CRD identity record invalid")
    for name, item in observation["storageControllerServiceAccounts"].items():
        prep.require(prep.metadata({"metadata": item}, name) == item and item["uid"] == prep.CONTROLLERS[name],
                     "storage controller ServiceAccount UID drift")
    bindings = observation["rbacInventory"]
    baseline = qualification["expectedInheritedRbacBaselineVerified"]
    prep.require(bindings == {"direct": [], "authenticatedGroup": sorted([
        {"name": name, "roleRef": {"apiGroup": "rbac.authorization.k8s.io", "kind": "ClusterRole", "name": name}}
        for name in baseline["systemAuthenticatedClusterRoleBindings"]
    ], key=candidate.encoded)} and observation["calicoPins"] == baseline["calicoPins"]
        and observation["builtinClusterRoleRulesSha256"] == {
            name: prep.sha(candidate.encoded(rules)) for name, rules in prep.BUILTIN_RULES.items()
        }, "successor inherited RBAC inventory mismatch")
    check_csr_inventory(observation["csrInventory"], certs, accounted, observed)
    prep.require(all(observation.get(key) is False for key in ("clusterMutationPerformed", "secretsQueried"))
                 and is_held(observation), "successor target flags invalid")
    return {"server": prep.SERVER, "context": observation["context"], "clusterUid": prep.CLUSTER_UID,
            "caSha256": prep.CA_SHA, "credentialPublicIdentitySha256": observation["before"]["selfSubjectReview"]["credentialPublicIdentitySha256"],
            "attemptId": observation["attemptId"], "observedAt": prep.utc(observed), "expiresAt": prep.utc(expires), "kubectl": prep.KUBECTL_PIN}


def read_server_version(client):
    prep.require(client.get("/version")["gitVersion"] == inventory.SERVER_VERSION, "Kubernetes server version differs from qualified inventory")


class CompleteLists:
    """Validate the collection envelopes used by the existing inventory helpers."""

    LIST_TYPES = {
        f"{prep.RBAC_API}/clusterrolebindings": (RBAC_VERSION, "ClusterRoleBindingList"),
        f"{prep.RBAC_API}/rolebindings": (RBAC_VERSION, "RoleBindingList"),
        prep.CSR_RESOURCE: ("certificates.k8s.io/v1", "CertificateSigningRequestList"),
    }

    def __init__(self, client):
        self.client = client

    def get(self, path):
        response = self.client.get(path)
        if path in self.LIST_TYPES:
            metadata = response["metadata"]
            revision = metadata.get("resourceVersion")
            remaining = metadata.get("remainingItemCount", 0)
            prep.require((response["apiVersion"], response["kind"]) == self.LIST_TYPES[path]
                         and isinstance(response.get("items"), list) and metadata.get("continue", "") == ""
                         and type(remaining) is int and remaining == 0
                         and isinstance(revision, str) and revision.isascii() and revision.isdecimal(),
                         "missing, incorrectly typed or incomplete supporting Kubernetes list")
            if path == prep.CSR_RESOURCE:
                for obj in response["items"]:
                    if obj["metadata"]["name"] in prep.CSR_NAMES.values():
                        prep.require(obj.get("apiVersion", "certificates.k8s.io/v1") == "certificates.k8s.io/v1"
                                     and obj.get("kind", "CertificateSigningRequest") == "CertificateSigningRequest"
                                     and obj["spec"].get("username") == prep.ADMIN and obj["spec"].get("groups") == prep.GROUPS
                                     and all(item.get("status") == "True" for item in obj.get("status", {}).get("conditions", [])),
                                     "live operational CSR creator, type or approval drift")
        return response


class DeadlineNativeClient(prep.NativeClient):
    """Keep every pre-submission kubectl call inside the signed window."""

    def __init__(self, path, deadline):
        self.deadline = deadline
        super().__init__(path)

    def invoke(self, args, data=None, *, end=None):
        return super().invoke(args, data, end=self.deadline if end is None else min(self.deadline, end))


def read_inventories(client, qualification):
    gateway = {}
    for name in prep.GATEWAY_CRDS:
        item = client.get("/apis/apiextensions.k8s.io/v1/customresourcedefinitions/" + name, optional=True)
        gateway[name] = "NotFound" if item is None else prep.metadata(item, name)
    controllers = {
        name: prep.metadata(client.get("/api/v1/namespaces/kube-system/serviceaccounts/" + name), name)
        for name in prep.CONTROLLERS
    }
    complete = CompleteLists(client)
    bindings = prep.binding_inventory(complete)
    calico, builtin = prep.inherited_baseline(client, bindings, qualification)
    return {"gatewayApiCrds": gateway, "storageControllerServiceAccounts": controllers, "rbacInventory": bindings,
            "calicoPins": calico, "builtinClusterRoleRulesSha256": builtin, "csrInventory": prep.csr_inventory(complete)}


def observe_target(issuance, disposition, *, root=ROOT, client_factory=None):
    started = prep.utcnow()
    # Keep certificate and prior-custody checks ahead of any native reads.
    checkpoint, qualification = load_checkpoint(root)
    sources = source_refs(checkpoint, root)
    revision = prep.revision(root)
    certs = verify_issuance(issuance, started, started, root)
    latest = min(prep.parse_utc(cert["notAfterUtc"]) for cert in certs.values()) - timedelta(seconds=1)
    expires = min(prep.parse_utc(prep.utc(started + prep.FRESHNESS)), latest,
                  prep.parse_utc(load_ref(disposition, root)["expiresAtUtc"]))
    accounted = verify_disposition(disposition, issuance, certs, qualification, started, started, expires, root)
    client = (client_factory or prep.NativeClient)(prep.ADMIN_CONFIG)
    before = prep.identity(client)
    check_identity(before)
    read_server_version(client)
    supporting = read_inventories(client, qualification)
    collisions = inventory.collect_collisions(client)
    after = prep.identity(client)
    now = prep.utcnow()
    observation = {
        "kind": TARGET_KIND, "startedAtUtc": prep.utc(started), "observedAtUtc": prep.utc(now), "expiresAtUtc": prep.utc(expires),
        "attemptId": "s414-" + uuid4().hex, "server": prep.SERVER, "context": client.context, "caPemSha256": prep.CA_SHA,
        "kubectl": prep.KUBECTL_PIN, "serverVersion": inventory.SERVER_VERSION, "before": before, "after": after,
        "collisions": collisions, **supporting, "sources": sources, "sourceRevision": revision,
        "operationalIssuance": issuance, "earlierCredentialDisposition": disposition,
        "clusterMutationPerformed": False, "secretsQueried": False, **FLAGS,
    }
    target_fields(observation, source_refs(checkpoint, root), qualification, certs, accounted, now)
    prep.require(revision == prep.revision(root), "Git base changed during target observation")
    return observation


def render_inputs(ref, now, root):
    observation = load_ref(ref, root)
    prep.require(observation.get("kind") == TARGET_KIND, "full successor target observation required")
    started, expires = (prep.parse_utc(observation[key]) for key in ("startedAtUtc", "expiresAtUtc"))
    checkpoint, qualification = load_checkpoint(root)
    issuance = observation["operationalIssuance"]
    certs = verify_issuance(issuance, started, expires, root)
    accounted = verify_disposition(observation["earlierCredentialDisposition"], issuance,
                                   certs, qualification, started, started, expires, root)
    target = target_fields(observation, source_refs(checkpoint, root), qualification, certs, accounted, now)
    prep.require(observation["sourceRevision"] == prep.revision(root), "target Git base differs from current Git base")
    return {**checkpoint, "target": {**target, "identityEvidence": ref}}


def validate_packet(path, now, root):
    raw = prep.regular(prep.repo_path(path, root)).read_bytes()
    packet = prep.object_json(raw)
    prep.require(packet.get("kind") == PACKET_KIND and packet.get("status") == "unsigned-held"
                 and packet.get("story") == "4.14" and packet.get("stageId") == "access-bootstrap"
                 and packet.get("stage1Objects") == STAGE1_OBJECTS and is_held(packet),
                 "exact held access-bootstrap packet scope required")
    refs = packet.get("evidence")
    required = {"targetObservation", "operationalIssuance", "earlierCredentialDisposition", "currentRecoveryPoint",
                "renderInputs", "plan", "accessBootstrapManifest"}
    prep.require(isinstance(refs, dict) and set(refs) == required and all(isinstance(refs[key], dict) for key in required),
                 "complete successor evidence required")
    start, end = (prep.parse_utc(packet[key]) for key in ("windowStartUtc", "windowEndUtc"))
    observation = load_ref(refs["targetObservation"], root)
    prep.require(observation.get("kind") == TARGET_KIND, "full successor target observation required")
    started, observed, expires = (prep.parse_utc(observation[key]) for key in ("startedAtUtc", "observedAtUtc", "expiresAtUtc"))
    prep.require(started <= observed <= min(now, start) and max(start, now) < end <= expires <= started + prep.FRESHNESS,
                 "target freshness does not cover proposed Stage 1 window")
    prep.require(observation["operationalIssuance"] == refs["operationalIssuance"]
                 and observation["earlierCredentialDisposition"] == refs["earlierCredentialDisposition"],
                 "target observation issuance or earlier credential binding mismatch")
    checkpoint, qualification = load_checkpoint(root)
    certs = verify_issuance(refs["operationalIssuance"], started, end, root)
    accounted = verify_disposition(refs["earlierCredentialDisposition"], refs["operationalIssuance"],
                                   certs, qualification, started, start, end, root)
    # Check that the proof already existed at the beginning of the proposed window.
    prep.verify_recovery(refs["currentRecoveryPoint"], end, root, now=min(now, start))
    binding = target_fields(observation, source_refs(checkpoint, root), qualification, certs, accounted, now)
    prep.require(observation["sourceRevision"] == prep.revision(root), "target Git base differs from current Git base")
    _, input_bytes = prep.verified_ref(refs["renderInputs"], root)
    inputs = prep.object_json(input_bytes)
    prep.require(inputs == {**checkpoint, "target": {**binding, "identityEvidence": refs["targetObservation"]}},
                 "render input changes checkpoint fields or differs from successor target")
    manifest_path, manifest = prep.verified_ref(refs["accessBootstrapManifest"], root)
    prep.require(manifest_path.name == candidate.FILES[0], "only 00-access-cluster.yaml is in Stage 1 scope")
    prep.stage1_documents(manifest)
    plan = candidate.build_plan(inputs, input_bytes, manifest_path.parent, root, now=now)
    plan_manifest = plan["manifests"][0]
    prep.require(plan_manifest == {"path": manifest_path.name, "bytes": len(manifest), "sha256": prep.sha(manifest)},
                 "held access-bootstrap manifest differs from reconstructed plan bytes")
    _, plan_raw = prep.verified_ref(refs["plan"], root)
    stage = plan["stages"][0]
    prep.require(plan_raw == candidate.encoded(plan) and packet.get("planSha256") == plan["planSha256"]
                 and stage["id"] == "access-bootstrap" and stage["identity"] == prep.ADMIN and stage["manifest"] == candidate.FILES[0]
                 and all(plan.get(key) is False for key in ("executable", "approvalGranted", "liveAcceptance", "namespaceCreationQualified"))
                 and plan["assessment"]["offlineComplete"] is True, "exact blocked access-bootstrap plan required")
    prep.predecessor_refs(inputs)
    return packet, prep.sha(raw), observation, certs, accounted, qualification, start, end


def validation_result(packet, packet_sha, observation, certs):
    return {"kind": "s414-stage1-successor-validation-v1", "offlineValidationPassed": True, "packetSha256": packet_sha,
            "planSha256": packet["planSha256"], "stageId": packet["stageId"], "stage1Objects": STAGE1_OBJECTS,
            "targetAttemptId": observation["attemptId"], "operationalPrincipalEvidence": certs, **FLAGS}


def verify_stage1_decision(decision_ref, packet, packet_sha, root):
    decision = signed_evidence(decision_ref, DECISION_NAMESPACE, root)
    prep.require(decision.get("authorizationGranted") is True
                 and decision == {"kind": "s414-stage1-successor-decision-v1", "story": "4.14", "stageId": "access-bootstrap",
                              "actor": prep.ADMIN, "authorizationGranted": True, "packetSha256": packet_sha,
                              "windowStartUtc": packet["windowStartUtc"], "windowEndUtc": packet["windowEndUtc"],
                              "operations": prep.manifest_operations(), "stage1Objects": STAGE1_OBJECTS},
                 "separate signed Stage 1 decision differs from the checked packet")


def pre_submit(path, decision_ref, *, root=ROOT, client_factory=None):
    packet, packet_sha, observation, certs, accounted, qualification, start, end = validate_packet(path, prep.utcnow(), root)
    verify_stage1_decision(decision_ref, packet, packet_sha, root)
    started = prep.utcnow()
    prep.require(start <= started < end, "Stage 1 decision window is inactive")
    client = client_factory(prep.ADMIN_CONFIG) if client_factory else DeadlineNativeClient(prep.ADMIN_CONFIG, end)
    before = prep.identity(client)
    prep.require(client.context == observation["context"] and before == observation["before"], "pre-submission target or actor changed")
    read_server_version(client)
    supporting = read_inventories(client, qualification)
    for field in ("gatewayApiCrds", "storageControllerServiceAccounts"):
        expected = observation[field]
        observed = supporting[field]
        prep.require(all((item["uid"] if item != "NotFound" else None) ==
                         (observed[name]["uid"] if observed[name] != "NotFound" else None)
                         for name, item in expected.items()), "pre-submission Gateway or storage controller drift")
    prep.require(all(supporting[field] == observation[field]
                     for field in ("rbacInventory", "calicoPins", "builtinClusterRoleRulesSha256")),
                 "pre-submission staging or inherited RBAC drift")
    check_csr_inventory(supporting["csrInventory"], certs, accounted, prep.utcnow())
    collisions = inventory.collect_collisions(client)
    check_collisions(collisions)
    after = prep.identity(client)
    finished = prep.utcnow()
    prep.require(before == after and start <= started <= finished < end, "pre-submission target, actor or window changed")
    return {**validation_result(packet, packet_sha, observation, certs), "kind": "s414-stage1-pre-submission-v1",
            "preSubmissionChecksPassed": True, "checkedAtUtc": prep.utc(finished),
            "startedAtUtc": prep.utc(started), "expiresAtUtc": prep.utc(end),
            "before": before, "after": after, "collisions": collisions, "decision": decision_ref,
            "clusterMutationPerformed": False, "secretsQueried": False}


PERMISSIONS_KIND = "s414-stage1-permission-reviews-v1"
PERMISSION_ATTRIBUTES = ("verb", "group", "resource", "namespace", "name")


def permission_matrix():
    """Expected Stage 1 reviews, keyed by principal and exact request attributes.

    The historical issuer is pinned by signed decisions. Keep this offline
    specification aligned with its request set via the parity test.
    """
    shared, observer = prep.PRINCIPALS["shared"], prep.PRINCIPALS["observer"]
    rbac = "rbac.authorization.k8s.io"
    expected = {
        (shared, "create", "", "namespaces", "", ""): True,
        (observer, "get", rbac, "clusterroles", "", "staging-shared-deploy"): True,
        (observer, "create", "authorization.k8s.io", "subjectaccessreviews", "", ""): True,
        (shared, "create", rbac, "clusterrolebindings", "", ""): False,
        (observer, "create", "", "namespaces", "", ""): False,
    }
    workloads = {
        "": ("pods",),
        "apps": ("deployments", "statefulsets", "daemonsets", "replicasets"),
        "batch": ("jobs", "cronjobs"),
    }
    for user in prep.PRINCIPALS.values():
        expected[user, "impersonate", "", "users", "", prep.ADMIN] = False
        for namespace in (candidate.APP, candidate.DATA):
            for verb in ("get", "list", "watch"):
                name = "s414-readback" if verb == "get" else ""
                expected[user, verb, "", "secrets", namespace, name] = False
            for group, resources in workloads.items():
                for resource in resources:
                    for verb in ("create", "update", "patch", "delete"):
                        name = "" if verb == "create" else "s414-readback"
                        expected[user, verb, group, resource, namespace, name] = False
    return expected


def validate_permissions(raw):
    """Check a complete offline matrix. No observer identity or live state is inferred."""
    document = prep.object_json(raw)
    remaining = permission_matrix()
    reviews = document.get("reviews")
    prep.require(set(document) == {"kind", "reviews"} and document["kind"] == PERMISSIONS_KIND
                 and isinstance(reviews, list) and len(reviews) == len(remaining),
                 "complete Stage 1 permission reviews required")
    allowed_count = 0
    for review in reviews:
        prep.require(isinstance(review, dict) and set(review) == {"spec", "status"},
                     "permission review requires request spec and response status")
        spec, status = review["spec"], review["status"]
        prep.require(isinstance(spec, dict) and set(spec) == {"user", "groups", "resourceAttributes"}
                     and isinstance(spec["user"], str) and spec["groups"] == prep.GROUPS,
                     "invalid permission review subject")
        attrs = spec["resourceAttributes"]
        prep.require(isinstance(attrs, dict) and set(attrs) == set(PERMISSION_ATTRIBUTES)
                     and all(isinstance(value, str) for value in attrs.values()),
                     "invalid permission review attributes")
        key = (spec["user"], *(attrs[field] for field in PERMISSION_ATTRIBUTES))
        prep.require(key in remaining, "duplicate or unexpected permission review")
        expected = remaining.pop(key)
        # Identity comparisons exclude JSON numbers and missing booleans, even for denials.
        prep.require(isinstance(status, dict) and set(status) <= {"allowed", "denied", "evaluationError", "reason"}
                     and status.get("allowed") is expected and status.get("evaluationError", "") == ""
                     and isinstance(status.get("reason", ""), str)
                     and type(status.get("denied", False)) is bool and not (expected and status.get("denied")),
                     "invalid or unexpected permission result")
        allowed_count += int(expected)
    return {**FLAGS, "kind": "s414-stage1-permission-check-v1", "reviewsSha256": prep.sha(raw),
            "reviewCount": len(reviews), "allowedCount": allowed_count, "deniedCount": len(reviews) - allowed_count,
            "permissionChecksPassed": True, "independentObserverCustody": False}


def check_receipt_fields(receipt, expected, variable, label):
    """Compare exact fields with JSON type fidelity, including false versus zero."""
    prep.require(set(receipt) == set(expected) | set(variable)
                 and all(candidate.encoded(receipt[k]) == candidate.encoded(v) for k, v in expected.items()), label)


def check_submission_receipt(ref, expected, root):
    check = load_ref(ref, root)
    check_receipt_fields(check, expected, ("startedAtUtc", "checkedAtUtc", "collisions"),
                         "pre-submission receipt differs from the signed scope or target")
    check_collisions(check["collisions"])
    return prep.parse_utc(check["startedAtUtc"]), prep.parse_utc(check["checkedAtUtc"])


def check_grant_receipts(objects, manifest):
    """Validate the shared object projection independently of the apply job's claims."""
    documents = prep.stage1_documents(manifest)
    prep.require(isinstance(objects, list) and len(objects) == len(documents), "four grant observations required")
    uids = set()
    for grant, doc in zip(objects, documents, strict=True):
        prep.require(isinstance(grant, dict) and isinstance(grant.get("metadata"), dict),
                     "invalid grant observation")
        meta = prep.metadata(grant, doc["metadata"]["name"])
        prep.require(meta["uid"] not in uids and meta["resourceVersion"].isascii(),
                     "duplicate grant UID or invalid resource version")
        uids.add(meta["uid"])
        fields = ("rules",) if doc["kind"] == "ClusterRole" else ("roleRef", "subjects")
        owners = {key: "s414-stage1-access-bootstrap" for key in ("metadata.labels", *fields)}
        expected = {**doc, "metadata": {**doc["metadata"], **meta}, "fieldOwners": owners}
        prep.require(candidate.encoded(grant) == candidate.encoded(expected),
                     "grant content, order or field ownership differs from the manifest")


def validate_readback(path, decision_ref, readback_path, *, root=ROOT):
    """Validate reported evidence offline. Receipt provenance remains a separate check."""
    now = prep.utcnow()
    packet, packet_sha, target, certs, _, _, start, end = validate_packet(path, now, root)
    verify_stage1_decision(decision_ref, packet, packet_sha, root)
    manifest_ref = packet["evidence"]["accessBootstrapManifest"]
    _, manifest = prep.verified_ref(manifest_ref, root)
    readback_raw = prep.regular(prep.repo_path(readback_path, root)).read_bytes()
    readback = prep.object_json(readback_raw)
    shared = {
        "packetSha256": packet_sha, "decisionSha256": decision_ref["attestation"]["sha256"],
        "planSha256": packet["planSha256"], "manifestSha256": manifest_ref["sha256"],
        "windowStartUtc": packet["windowStartUtc"], "windowEndUtc": packet["windowEndUtc"],
        "targetAttemptId": target["attemptId"], "server": target["server"], "caPemSha256": target["caPemSha256"],
    }
    observer = certs["observer"]
    actor = {key: observer[key] for key in ("username", "groups", "credentialPublicIdentitySha256")}
    identity = {**target["before"], "selfSubjectReview": actor}
    common = ("startedAtUtc", "observedAtUtc", "objects")
    check_receipt_fields(readback, {
        **shared, "kind": "s414-stage1-observer-readback-v1", "before": identity, "after": identity,
        "observerNotAfterUtc": observer["notAfterUtc"],
        "builtinClusterRoleRulesSha256": target["builtinClusterRoleRulesSha256"],
    }, (*common, "applyReceipt", "permissionReviews"), "observer identity, target or readback binding mismatch")

    applied = load_ref(readback["applyReceipt"], root)
    # Hash the original document bytes with their delimiters, as sent by stage1_phase.
    digests = [prep.sha(b"---\n" + part) for part in manifest.split(b"---\n")[1:]]
    check_receipt_fields(applied, {
        **shared, "kind": "s414-stage1-apply-receipt-v1", "before": target["before"], "after": target["after"],
        "dryRunDocumentSha256": digests, "createdDocumentSha256": digests,
    }, (*common, "preDryRun", "dryRunCompletedAtUtc", "preCreate"), "apply receipt or document sequence mismatch")

    submission = {
        **validation_result(packet, packet_sha, target, certs), "kind": "s414-stage1-pre-submission-v1",
        "preSubmissionChecksPassed": True, "expiresAtUtc": packet["windowEndUtc"], "decision": decision_ref,
        "before": target["before"], "after": target["after"], "clusterMutationPerformed": False, "secretsQueried": False,
    }
    dry_start, dry_checked = check_submission_receipt(applied["preDryRun"], submission, root)
    create_start, create_checked = check_submission_receipt(applied["preCreate"], submission, root)
    prep.require(applied["preDryRun"]["sha256"] != applied["preCreate"]["sha256"],
                 "distinct pre-submission checks required")
    observed = prep.parse_utc(readback["observedAtUtc"])
    prep.require(start <= prep.parse_utc(applied["startedAtUtc"]) <= dry_start <= dry_checked
                 <= prep.parse_utc(applied["dryRunCompletedAtUtc"]) <= create_start <= create_checked
                 <= prep.parse_utc(applied["observedAtUtc"]) <= prep.parse_utc(readback["startedAtUtc"])
                 <= observed <= now < end, "apply and observer evidence outside decision window or out of order")
    check_grant_receipts(readback["objects"], manifest)
    prep.require(candidate.encoded(applied["objects"]) == candidate.encoded(readback["objects"]),
                 "observer grant observations differ from apply receipt")
    _, reviews = prep.verified_ref(readback["permissionReviews"], root)
    result = validate_permissions(reviews)
    prep.require(prep.utcnow() < end, "decision window expired during readback validation")
    return {**result, **shared, "kind": "s414-stage1-readback-validation-v1",
            "applyReceiptSha256": readback["applyReceipt"]["sha256"], "readbackSha256": prep.sha(readback_raw),
            "observedAtUtc": readback["observedAtUtc"], "offlineValidationPassed": True,
            "receiptProvenanceVerified": False}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="operation", required=True)
    for op in ("observe-target", "render-inputs", "validate", "validate-permissions", "validate-readback", "pre-submit"):
        sub = subparsers.add_parser(op)
        if op == "observe-target":
            for arg in ("issuance", "disposition"):
                sub.add_argument("--" + arg, required=True, type=Path)
        elif op == "render-inputs":
            sub.add_argument("--target-observation", required=True, type=Path)
        elif op == "validate-permissions":
            sub.add_argument("--reviews", required=True, type=Path)
        else:
            sub.add_argument("--packet", required=True, type=Path)
            if op in ("pre-submit", "validate-readback"):
                for arg in ("decision", "decision-signature"):
                    sub.add_argument("--" + arg, required=True, type=Path)
            if op == "validate-readback":
                sub.add_argument("--readback", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        if args.operation == "observe-target":
            result = observe_target(prep.repo_ref(args.issuance), prep.repo_ref(args.disposition))
        elif args.operation == "render-inputs":
            result = render_inputs(prep.repo_ref(args.target_observation), prep.utcnow(), ROOT)
        elif args.operation == "validate":
            packet, packet_sha, observation, certs, *_ = validate_packet(args.packet, prep.utcnow(), ROOT)
            result = validation_result(packet, packet_sha, observation, certs)
        elif args.operation == "validate-permissions":
            result = validate_permissions(prep.regular(args.reviews).read_bytes())
        else:
            decision = {"attestation": prep.repo_ref(args.decision, ROOT),
                        "signature": prep.repo_ref(args.decision_signature, ROOT)}
            if args.operation == "validate-readback":
                result = validate_readback(args.packet, decision, args.readback, root=ROOT)
            else:
                result = pre_submit(args.packet, decision, root=ROOT)
        sys.stdout.write(candidate.encoded(result).decode("utf-8"))
        return 0
    except prep.Refusal as error:
        print(f"refused: {error}", file=sys.stderr)
    except candidate.ERROR:
        print("refused: successor candidate inputs or exact plan are invalid", file=sys.stderr)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, subprocess.SubprocessError):
        print("refused: missing, malformed or unreadable local artifact or native response", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
