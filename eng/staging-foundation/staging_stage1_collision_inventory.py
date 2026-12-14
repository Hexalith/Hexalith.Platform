#!/usr/bin/env python3
"""Review or collect supplemental Story 4.14 collision evidence."""

import argparse
from pathlib import Path
import subprocess
import sys
from urllib.parse import urlencode

import candidate
import staging_stage1_prep as prep


RESOURCES = (
    ("rbac.authorization.k8s.io/v1", "clusterroles", "ClusterRole", tuple(prep.GRANTS)),
    ("rbac.authorization.k8s.io/v1", "clusterrolebindings", "ClusterRoleBinding", tuple(prep.GRANTS)),
    ("v1", "namespaces", "Namespace", (candidate.APP, candidate.DATA)),
    ("storage.k8s.io/v1", "storageclasses", "StorageClass", ("hexalith-staging",)),
    ("scheduling.k8s.io/v1", "priorityclasses", "PriorityClass", ("hexalith-staging",)),
    ("admissionregistration.k8s.io/v1", "validatingadmissionpolicies", "ValidatingAdmissionPolicy", candidate.policy_names()),
    ("admissionregistration.k8s.io/v1", "validatingadmissionpolicybindings", "ValidatingAdmissionPolicyBinding", candidate.policy_names()),
)
SERVER_VERSION = "v1.36.7"
FLAGS = {**prep.FLAGS, "stage1Released": False}


def collision_requests():
    requests = {}
    for api_version, resource, kind, names in RESOURCES:
        prefix = "/api" if api_version == "v1" else "/apis"
        for name in names:
            query = urlencode({"fieldSelector": f"metadata.name={name}", "limit": 1})
            requests[f"{kind}/{name}"] = {
                "path": f"{prefix}/{api_version}/{resource}?{query}",
                "apiVersion": api_version,
                "kind": f"{kind}List",
            }
    return requests


def collect_collisions(client):
    results = {}
    for key, request in collision_requests().items():
        # A successful name-filtered list establishes that the collection is served.
        # Any transport or API error, including a route-level 404, is a refusal.
        response = client.get(request["path"])
        prep.require(isinstance(response, dict) and response.get("apiVersion") == request["apiVersion"]
                     and response.get("kind") == request["kind"], "unexpected collision-list type: " + key)
        metadata = response.get("metadata")
        items = response.get("items")
        prep.require(isinstance(metadata, dict) and isinstance(items, list), "invalid collision list: " + key)
        remaining = metadata.get("remainingItemCount", 0)
        prep.require(metadata.get("continue", "") == "" and type(remaining) is int and remaining == 0,
                     "incomplete collision list: " + key)
        revision = metadata.get("resourceVersion")
        prep.require(isinstance(revision, str) and revision.isascii() and revision.isdecimal(),
                     "missing collision-list resourceVersion: " + key)
        prep.require(not items, "possible staging object collision: " + key)
        results[key] = {**request, "resourceVersion": revision, "present": False}
    return results


def observe(client):
    started = prep.utcnow()
    expires = started + prep.FRESHNESS
    before = prep.identity(client)
    prep.require(client.get("/version").get("gitVersion") == SERVER_VERSION, "Kubernetes server version differs from qualified inventory")
    collisions = collect_collisions(client)
    after = prep.identity(client)
    prep.require(before == after, "native target or actor changed during collision observation")
    observed = prep.utcnow()
    prep.require(started <= observed < expires, "collision observation timing invalid")
    return {
        "kind": "s414-stage1-collision-observation-v1",
        "startedAtUtc": prep.utc(started),
        "observedAtUtc": prep.utc(observed),
        "expiresAtUtc": prep.utc(expires),
        "server": prep.SERVER,
        "context": client.context,
        "caPemSha256": prep.CA_SHA,
        "kubectl": prep.KUBECTL_PIN,
        "serverVersion": SERVER_VERSION,
        "before": before,
        "after": after,
        "collisions": collisions,
        "sources": {name: prep.repo_ref(Path(path)) for name, path in (
            ("collisionCollector", __file__),
            ("nativeClient", prep.__file__),
            ("candidate", candidate.__file__),
        )},
        "clusterMutationPerformed": False,
        "secretsQueried": False,
        **FLAGS,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("scope", "observe"),
                        help="print the offline request scope or collect the reviewed read-only inventory")
    args = parser.parse_args(argv)
    try:
        if args.operation == "scope":
            result = {
                "kind": "s414-stage1-collision-scope-v1",
                "server": prep.SERVER,
                "serverVersion": SERVER_VERSION,
                "targetChecksBeforeAndAfter": {"namespaceGet": "/api/v1/namespaces/kube-system",
                                               "identityReview": "SelfSubjectReview", "verifyTls": True},
                "versionGet": "/version",
                "collisionGets": collision_requests(),
                **FLAGS,
            }
        else:
            result = observe(prep.NativeClient(prep.ADMIN_CONFIG))
        sys.stdout.write(candidate.encoded(result).decode("utf-8"))
        return 0
    except prep.Refusal as error:
        print(f"refused: {error}", file=sys.stderr)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, subprocess.SubprocessError):
        print("refused: missing, malformed or unreadable local artifact or native response", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
