"""Render the actual maintained chart, then verify the hosted security boundaries."""

import copy
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

import yaml


HERE = Path(__file__).resolve().parent
HELM = os.environ.get("HELM_BIN") or shutil.which("helm")
APPLICATION = {
    "image": {"digest": "sha256:" + "a" * 64, "pullSecretName": "fixture-registry-pull"},
    "sourceRevision": "b" * 40,
    "identity": {
        "authority": "https://human.fixture.invalid/realm",
        "issuer": "https://human.fixture.invalid/realm",
        "audience": "timesheets-fixture",
        "workloadAuthority": "https://authority.fixture.invalid/workload-authority",
        "workloadIssuer": "https://authority.fixture.invalid/workload-authority",
        "tokenEndpoint": "https://authority.fixture.invalid/workload-authority/token",
        "secretName": "fixture-client-reference",
    },
    "dapr": {"appTokenSecretName": "fixture-app-channel", "apiTokenSecretName": "fixture-sidecar-channel"},
    "ingress": {"enabled": True, "gateway": {"name": "fixture-gateway", "sectionName": "fixture-https"}},
}
ENVIRONMENT = {
    "trustDomain": "fixture-staging.invalid",
    "redis": {"host": "fixture-redis.hexalith-staging-data.svc.cluster.local:6380", "passwordSecretName": "fixture-redis-credential"},
    "network": {
        "gatewayNamespace": "fixture-ingress",
        "gatewayPodLabels": {"app.kubernetes.io/name": "fixture-gateway"},
        "egress": [{"to": [{"namespaceSelector": {"matchLabels": {"kubernetes.io/metadata.name": "hexalith-staging-data"}},
                               "podSelector": {"matchLabels": {"app.kubernetes.io/name": "fixture-redis"}}}],
                    "ports": [{"protocol": "TCP", "port": 6380}]}],
    },
}
PROJECT_APPLICATION = {
    **APPLICATION,
    "profile": "project-staging",
    "projectWorkflow": {
        "tenantId": "fixture-tenant",
        "projectId": "fixture-project",
        "approverPartyIds": ["fixture-approver"],
        "evidencePolicy": {
            "legalHoldPolicyConfigured": True,
            "tenantRetentionOverridePolicyConfigured": True,
            "commentSensitivityPolicyConfigured": True,
        },
        "authorityGatewayEndpoint": "https://eventstore.fixture.invalid",
        "authorityClient": {
            "authority": "https://identity.fixture.invalid/realm",
            "tokenEndpoint": "https://identity.fixture.invalid/realm/token",
            "scope": "tenants:read projects.read",
            "secretName": "fixture-authority-client",
        },
        "routeCatalog": {"stateStore": "fixture-catalog", "stateKey": "fixture-staging-authority"},
    },
    "ingress": {
        **APPLICATION["ingress"],
        "projectRelease": {
            "controllerName": "gateway.fixture.invalid/controller",
            "controllerQualificationDigest": "sha256:" + "1" * 64,
            "activationReadbackDigest": "sha256:" + "2" * 64,
            "approvedTimeLedgerOpeningDigest": "sha256:" + "3" * 64,
            "activityTypeCatalogOpeningDigest": "sha256:" + "4" * 64,
        },
    },
}


def scoped_egress(namespace, app, *ports):
    return {
        "to": [{
            "namespaceSelector": {"matchLabels": {"kubernetes.io/metadata.name": namespace}},
            "podSelector": {"matchLabels": {"app.kubernetes.io/name": app}},
        }],
        "ports": [{"protocol": protocol, "port": port} for protocol, port in ports],
    }


PROJECT_ENVIRONMENT = {
    **ENVIRONMENT,
    "profile": "project-staging",
    "network": {
        **ENVIRONMENT["network"],
        "egress": [
            scoped_egress("kube-system", "fixture-dns", ("UDP", 53), ("TCP", 53)),
            scoped_egress("dapr-system", "fixture-sentry", ("TCP", 50001)),
            scoped_egress("hexalith-staging", "eventstore", ("TCP", 50002)),
            *ENVIRONMENT["network"]["egress"],
            scoped_egress("hexalith-staging-data", "fixture-catalog-redis", ("TCP", 6380)),
            scoped_egress("hexalith-identity", "fixture-issuer", ("TCP", 443)),
            scoped_egress("fixture-ingress", "fixture-gateway", ("TCP", 443)),
        ],
    },
    "projectWorkflow": {
        "tenantId": "fixture-tenant",
        "projectId": "fixture-project",
        "negativeTenantId": "fixture-second-tenant",
        "catalogStateSecretName": "fixture-catalog-credential",
        "runner": {"namespace": "fixture-runner-ns", "podLabels": {"app.kubernetes.io/name": "fixture-sdk-proxy"}},
    },
}


def pinned_eventstore_source(relative_path):
    """Read the exact SDK source named by Platform, even from a linked worktree."""
    project = HERE.parents[1]
    source = os.environ.get("EVENTSTORE_SOURCE_ROOT", project / "references/Hexalith.EventStore")
    revision = subprocess.check_output(
        ["git", "-C", str(project), "rev-parse", "HEAD:references/Hexalith.EventStore"],
        text=True, timeout=30,
    ).strip()
    return subprocess.check_output(
        ["git", "-C", str(source), "show", f"{revision}:{relative_path}"], text=True, timeout=30,
    )


@unittest.skipUnless(HELM, "Helm required; set HELM_BIN to the qualified local tool")
class HostedChartTests(unittest.TestCase):
    """Fixture values never represent installed credentials, images, realms, or policy."""

    def render(self, values=None, *, environment=False, namespace="hexalith-staging", succeeds=True):
        chart = HERE / ("environment-chart" if environment else "chart")
        with tempfile.TemporaryDirectory(prefix="timesheets-chart-") as temporary:
            values_path = Path(temporary) / "values.json"
            values_path.write_text(json.dumps(values or {}), encoding="utf-8")
            result = subprocess.run([HELM, "template", "hexalith-platform", str(chart), "--namespace", namespace,
                                     "--values", str(values_path)], capture_output=True, text=True, timeout=30, check=False)
        if succeeds:
            self.assertEqual(result.returncode, 0, result.stderr)
            return [document for document in yaml.safe_load_all(result.stdout) if document]
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        return result.stderr

    def test_unbound_candidate_never_renders_a_deployment(self):
        self.assertIn("retained image digest is required", self.render(succeeds=False))

    def test_digest_pinned_image_source_revision_and_split_ports(self):
        documents = self.render(APPLICATION)
        deployment = next(item for item in documents if item["kind"] == "Deployment")
        pod = deployment["spec"]["template"]["spec"]
        self.assertEqual(deployment["metadata"]["annotations"]["hexalith.com/source-revision"], "b" * 40)
        self.assertEqual(pod["containers"][0]["image"], "registry.hexalith.com/timesheets@sha256:" + "a" * 64)
        self.assertEqual([(port["name"], port["containerPort"]) for port in pod["containers"][0]["ports"]], [("public", 8080), ("internal", 8081)])
        self.assertEqual(pod["priorityClassName"], "hexalith-staging")
        self.assertEqual(pod["preemptionPolicy"], "Never")
        self.assertTrue(pod["securityContext"]["runAsNonRoot"])
        self.assertEqual(pod["securityContext"]["seccompProfile"]["type"], "RuntimeDefault")
        self.assertEqual(pod["containers"][0]["securityContext"]["capabilities"]["drop"], ["ALL"])
        self.assertEqual(pod["containers"][0]["readinessProbe"]["httpGet"], {"path": "/ready", "port": "internal"})

    def test_public_route_matches_owner_allowlist_and_never_internal_surface(self):
        route = next(item for item in self.render(APPLICATION) if item["kind"] == "HTTPRoute")
        self.assertEqual(route["spec"]["parentRefs"][0]["namespace"], "hexalith-staging-data")
        self.assertEqual(route["spec"]["hostnames"], ["timesheets.hexalith.com"])
        matches = route["spec"]["rules"][0]["matches"]
        actual = {(item["path"]["type"], item["path"]["value"]) for item in matches}
        expected = {("Exact", path) for path in ["/api/timesheets/magic-links/confirm", "/api/timesheets/magic-links/confirm/submit",
                    "/api/timesheets/magic-links/adjust", "/api/timesheets/magic-links/adjust/submit", "/metadata/timesheets"]}
        expected.add(("PathPrefix", "/api/timesheets/magic-links/confirmation-capabilities"))
        self.assertEqual(actual, expected)
        self.assertEqual(route["spec"]["rules"][0]["backendRefs"], [{"name": "timesheets-public", "port": 8080}])

    def test_registry_pull_secret_is_required_and_only_referenced_by_the_pod(self):
        missing = copy.deepcopy(APPLICATION)
        del missing["image"]["pullSecretName"]
        self.assertIn("existing image.pullSecretName is required", self.render(missing, succeeds=False))
        documents = self.render(APPLICATION)
        pod = next(item for item in documents if item["kind"] == "Deployment")["spec"]["template"]["spec"]
        self.assertEqual(pod["imagePullSecrets"], [{"name": "fixture-registry-pull"}])
        self.assertFalse({"Secret", "Role", "RoleBinding"} & {item["kind"] for item in documents})
        self.assertNotIn("fixture-registry-pull", json.dumps(pod["containers"]))

    def test_dapr_and_application_use_the_same_existing_token_secrets(self):
        documents = self.render(APPLICATION)
        pod = next(item for item in documents if item["kind"] == "Deployment")["spec"]["template"]
        annotations = pod["metadata"]["annotations"]
        environment = {item["name"]: item["valueFrom"]["secretKeyRef"] for item in pod["spec"]["containers"][0]["env"]}
        self.assertEqual(annotations["dapr.io/app-port"], "8081")
        self.assertEqual(environment["APP_API_TOKEN"], {"name": annotations["dapr.io/app-token-secret"], "key": "token"})
        self.assertEqual(environment["DAPR_API_TOKEN"], {"name": annotations["dapr.io/api-token-secret"], "key": "token"})
        self.assertEqual(annotations["dapr.io/sidecar-listen-addresses"], "127.0.0.1")

    def test_application_package_does_not_own_environment_or_data(self):
        self.assertEqual({item["kind"] for item in self.render(APPLICATION)}, {"ConfigMap", "Service", "Deployment", "HTTPRoute"})
        config = next(item["data"] for item in self.render(APPLICATION) if item["kind"] == "ConfigMap")
        self.assertEqual(config["Timesheets__LiveDaprFixture__Enabled"], "false")
        self.assertEqual(config["Timesheets__InternalSurface__AllowOnAnyPort"], "false")
        self.assertEqual(config["Authentication__WorkloadIssuer__EnableResourceBindingRequests"], "true")
        self.assertEqual(config["Authentication__JwtBearer__Authority"], "https://human.fixture.invalid/realm")
        self.assertEqual(config["Authentication__WorkloadJwtBearer__Authority"], "https://authority.fixture.invalid/workload-authority")
        self.assertFalse(any("SigningKey" in key or "Migration" in key or "ClientSecret" in key for key in config))

    def test_recovery_and_remove_workloads_keep_ingress_closed(self):
        for mode in ("recovery", "remove-workloads"):
            with self.subTest(mode=mode):
                values = dict(APPLICATION, mode=mode)
                documents = self.render(values)
                self.assertNotIn("HTTPRoute", {item["kind"] for item in documents})
                deployments = [item for item in documents if item["kind"] == "Deployment"]
                if mode == "recovery":
                    self.assertEqual(deployments[0]["spec"]["replicas"], 0)
                else:
                    self.assertFalse(deployments)

    def test_ingress_is_closed_unless_explicitly_enabled(self):
        values = copy.deepcopy(APPLICATION)
        values["ingress"]["enabled"] = False
        self.assertNotIn("HTTPRoute", {item["kind"] for item in self.render(values)})

    def test_invalid_namespace_digest_source_https_or_algorithms_refuse(self):
        for section, key, value in (("image", "digest", "latest"), ("identity", "authority", "http://authority.fixture.invalid"),
                                    ("identity", "tokenEndpoint", "https://user:password@authority.fixture.invalid/token"),
                                    ("identity", "workloadAuthority", "http://authority.fixture.invalid"),
                                    ("identity", "allowedAlgorithms", ["HS256"])):
            with self.subTest(key=key):
                values = copy.deepcopy(APPLICATION)
                values[section][key] = value
                self.render(values, succeeds=False)
        self.render(dict(APPLICATION, sourceRevision="main"), succeeds=False)
        self.render(APPLICATION, namespace="default", succeeds=False)
        values = copy.deepcopy(APPLICATION)
        values["dapr"]["configuration"] = "uninstalled-configuration"
        self.render(values, succeeds=False)

    def test_environment_scope_enables_durable_shared_rebuild_only_for_owner(self):
        documents = self.render(ENVIRONMENT, environment=True)
        self.assertNotIn("Secret", {item["kind"] for item in documents})
        component = next(item for item in documents if item["kind"] == "Component")
        self.assertEqual(component["metadata"]["name"], "timesheets-readmodels")
        self.assertEqual(component["scopes"], ["timesheets"])
        metadata = {item["name"]: item for item in component["spec"]["metadata"]}
        self.assertEqual(metadata["enableTLS"]["value"], "true")
        self.assertEqual(metadata["actorStateStore"]["value"], "false")
        self.assertEqual(metadata["redisPassword"]["secretKeyRef"]["name"], "fixture-redis-credential")
        configuration = next(item["spec"] for item in documents if item["kind"] == "Configuration")
        self.assertEqual(configuration["features"], [{"name": "HotReload", "enabled": False}])
        access = configuration["accessControl"]
        self.assertEqual(access["defaultAction"], "deny")
        self.assertEqual(len(access["policies"]), 1)
        caller = access["policies"][0]
        self.assertEqual((caller["appId"], caller["namespace"], caller["trustDomain"]), ("eventstore", "hexalith-staging", "fixture-staging.invalid"))
        self.assertIn({"name": "/project/rebuild/shared/v1", "httpVerb": ["POST"], "action": "allow"}, caller["operations"])
        self.assertFalse(any("*" in operation["name"] for operation in caller["operations"]))
        role = next(item for item in documents if item["kind"] == "Role")
        self.assertEqual(role["rules"], [{"apiGroups": [""], "resources": ["secrets"], "resourceNames": ["fixture-redis-credential"], "verbs": ["get"]}])

    def test_network_policy_restricts_public_and_private_listeners_independently(self):
        policy = next(item["spec"] for item in self.render(ENVIRONMENT, environment=True) if item["kind"] == "NetworkPolicy")
        self.assertEqual(set(policy["policyTypes"]), {"Ingress", "Egress"})
        public, private = policy["ingress"]
        self.assertEqual(public["ports"], [{"protocol": "TCP", "port": 8080}])
        self.assertEqual(public["from"][0]["namespaceSelector"]["matchLabels"]["kubernetes.io/metadata.name"], "fixture-ingress")
        self.assertEqual(private["from"], [{"podSelector": {"matchLabels": {"app.kubernetes.io/name": "eventstore"}}}])
        self.assertEqual({entry["port"] for entry in private["ports"]}, {8081, 50002})
        self.assertEqual(policy["egress"], ENVIRONMENT["network"]["egress"])

    def test_missing_or_default_open_environment_bindings_refuse(self):
        self.render(environment=True, succeeds=False)
        values = copy.deepcopy(ENVIRONMENT)
        values["trustDomain"] = "public"
        self.render(values, environment=True, succeeds=False)
        values = copy.deepcopy(ENVIRONMENT)
        values["network"]["egress"] = []
        self.render(values, environment=True, succeeds=False)
        values["network"]["egress"] = [{}]
        self.render(values, environment=True, succeeds=False)

    def test_caller_supplied_secret_literals_are_not_supported_values(self):
        values = copy.deepcopy(APPLICATION)
        values["identity"]["clientSecret"] = "must-not-be-rendered"
        self.render(values, succeeds=False)

    def test_private_acl_stays_in_parity_with_installed_sdk_routes(self):
        source = pinned_eventstore_source(
            "src/Hexalith.EventStore.DomainService/EventStoreDomainServiceExtensions.cs",
        )
        expected = set(re.findall(r'"(/(?:project|process|query|replay-state|admin)[^" ]*)"', source))
        self.assertIn("/project/rebuild/shared/v1", expected)
        configuration = next(item["spec"] for item in self.render(ENVIRONMENT, environment=True) if item["kind"] == "Configuration")
        actual = {item["name"] for item in configuration["accessControl"]["policies"][0]["operations"]}
        self.assertEqual(actual, expected)

    def test_project_readiness_requires_the_sdk_committed_catalog(self):
        registration = pinned_eventstore_source(
            "src/Hexalith.EventStore.ServiceDefaults/Routing/RouteCatalogServiceCollectionExtensions.cs",
        )
        self.assertIn('AddCheck<RouteCatalogReadinessCheck>("route-catalog", tags: ["ready"])', registration)
        readiness = pinned_eventstore_source(
            "src/Hexalith.EventStore.ServiceDefaults/Routing/RouteCatalogReadinessCheck.cs",
        )
        self.assertIn("authority.ReadbackAsync", readiness)
        self.assertIn("readback.Serving ?", readiness)
        deployment = next(item for item in self.render(PROJECT_APPLICATION) if item["kind"] == "Deployment")
        pod = deployment["spec"]["template"]
        self.assertEqual(pod["metadata"]["annotations"]["dapr.io/app-port"], "8081")
        self.assertEqual(pod["spec"]["containers"][0]["readinessProbe"]["httpGet"],
                         {"path": "/ready", "port": "internal"})

    def test_project_profile_binds_owner_providers_and_existing_secret_refs(self):
        documents = self.render(PROJECT_APPLICATION)
        config = next(item["data"] for item in documents if item["kind"] == "ConfigMap")
        self.assertEqual(
            {key: value for key, value in config.items() if key.startswith("Timesheets__ProjectWorkflow__")},
            {
                "Timesheets__ProjectWorkflow__Enabled": "true",
                "Timesheets__ProjectWorkflow__TenantId": "fixture-tenant",
                "Timesheets__ProjectWorkflow__ProjectId": "fixture-project",
                "Timesheets__ProjectWorkflow__ApproverPartyIds__0": "fixture-approver",
                "Timesheets__ProjectWorkflow__EvidencePolicy__LegalHoldPolicyConfigured": "true",
                "Timesheets__ProjectWorkflow__EvidencePolicy__TenantRetentionOverridePolicyConfigured": "true",
                "Timesheets__ProjectWorkflow__EvidencePolicy__CommentSensitivityPolicyConfigured": "true",
                "Timesheets__ProjectWorkflow__EvidencePolicy__ProjectionCommentsAllowed": "false",
                "Timesheets__ProjectWorkflow__AuthorityGatewayEndpoint": "https://eventstore.fixture.invalid",
            },
        )
        self.assertEqual(config["EventStore__Authentication__GrantType"], "client_credentials")
        self.assertEqual(config["EventStore__Authentication__Authority"], "https://identity.fixture.invalid/realm")
        self.assertEqual(config["EventStore__Authentication__TokenEndpoint"], "https://identity.fixture.invalid/realm/token")
        self.assertEqual(config["EventStore__Authentication__Scope"], "tenants:read projects.read")
        self.assertEqual(config["EventStore__RouteCatalog__Profile"], "Production")
        self.assertEqual(config["EventStore__RouteCatalog__StateStore"], "fixture-catalog")
        self.assertEqual(config["EventStore__RouteCatalog__StateKey"], "fixture-staging-authority")
        self.assertEqual(config["EventStore__RouteCatalog__DevelopmentFixture"], "false")
        self.assertEqual(config["Timesheets__LiveDaprFixture__Enabled"], "false")
        self.assertEqual(config["DOTNET_ENVIRONMENT"], "Staging")
        self.assertNotIn("Secret", {item["kind"] for item in documents})
        pod = next(item["spec"]["template"] for item in documents if item["kind"] == "Deployment")
        self.assertEqual(pod["spec"]["priorityClassName"], "hexalith-staging")
        self.assertEqual(pod["spec"]["preemptionPolicy"], "Never")
        env = pod["spec"]["containers"][0]["env"]
        refs = {item["name"]: item["valueFrom"]["secretKeyRef"] for item in env}
        self.assertEqual(refs, {
            "Authentication__WorkloadIssuer__ClientId": {"name": "fixture-client-reference", "key": "client-id"},
            "Authentication__WorkloadIssuer__ClientSecret": {"name": "fixture-client-reference", "key": "client-secret"},
            "EventStore__Authentication__ClientId": {"name": "fixture-authority-client", "key": "client-id"},
            "EventStore__Authentication__ClientSecret": {"name": "fixture-authority-client", "key": "client-secret"},
            "APP_API_TOKEN": {"name": "fixture-app-channel", "key": "token"},
            "DAPR_API_TOKEN": {"name": "fixture-sidecar-channel", "key": "token"},
        })
        self.assertFalse(any("SigningKey" in key or "DevelopmentBootstrap" in key for key in config))
        changed = copy.deepcopy(PROJECT_APPLICATION)
        changed["projectWorkflow"]["approverPartyIds"].append("fixture-next-approver")
        changed_pod = next(item["spec"]["template"] for item in self.render(changed) if item["kind"] == "Deployment")
        self.assertNotEqual(pod["metadata"]["annotations"]["checksum/runtime"],
                            changed_pod["metadata"]["annotations"]["checksum/runtime"])

    def test_project_ingress_matches_only_the_five_owner_posts(self):
        route = next(item for item in self.render(PROJECT_APPLICATION) if item["kind"] == "HTTPRoute")
        self.assertEqual(route["spec"]["hostnames"], ["timesheets.hexalith.com"])
        self.assertEqual(route["spec"]["parentRefs"], [{
            "name": "fixture-gateway", "namespace": "hexalith-staging-data", "sectionName": "fixture-https",
        }])
        self.assertEqual(route["metadata"]["annotations"], {
            "hexalith.com/gateway-controller": "gateway.fixture.invalid/controller",
            "hexalith.com/gateway-controller-qualification": "sha256:" + "1" * 64,
            "hexalith.com/catalog-activation-readback": "sha256:" + "2" * 64,
            "hexalith.com/approved-time-ledger-opening": "sha256:" + "3" * 64,
            "hexalith.com/activity-type-catalog-opening": "sha256:" + "4" * 64,
        })
        rules = route["spec"]["rules"]
        self.assertEqual(len(rules), 1)
        self.assertEqual(rules[0]["backendRefs"], [{"name": "timesheets-public", "port": 8080}])
        matches = rules[0]["matches"]
        self.assertEqual(len(matches), 5)
        self.assertEqual({match["method"] for match in matches}, {"POST"})
        self.assertEqual({match["path"]["value"] for match in matches if match["path"]["type"] == "Exact"},
                         {"/api/timesheets/time-entries", "/api/timesheets/approved-ledger"})
        patterns = [m["path"]["value"] for m in matches if m["path"]["type"] == "RegularExpression"]
        self.assertEqual(len(patterns), 3)
        self.assertTrue(all(pattern.startswith("^/api/timesheets/time-entries/") and pattern.endswith("$")
                            for pattern in patterns))

        def reached(path, method="POST"):
            return sum(match["method"] == method and
                       (match["path"]["value"] == path if match["path"]["type"] == "Exact"
                        else re.fullmatch(match["path"]["value"], path) is not None)
                       for match in matches)

        public = "/api/timesheets"
        valid = [f"{public}/time-entries", f"{public}/approved-ledger", *[
            f"{public}/time-entries/{entry}/{action}"
            for entry in ("a", "A9", "fixture.id-1", "fixture_id-1", "a" * 256)
            for action in ("submit", "approve", "corrections")
        ]]
        for path in valid:
            with self.subTest(path=path):
                self.assertEqual(reached(path), 1)
                for method in ("GET", "HEAD", "OPTIONS", "PUT", "DELETE", "PATCH"):
                    self.assertEqual(reached(path, method), 0)
        for path in ("/", "/process", "/query", "/project/v2", "/project/rebuild/shared/v1", "/replay-state",
                     "/admin/operational-index-metadata", "/ready", "/metadata/timesheets",
                     f"{public}/magic-links/confirm", f"{public}/time-entries/",
                     f"{public}/approved-ledger/another", f"{public}/time-entries/id/submit/more",
                     f"{public}/time-entries/id/submit/", f"{public}/time-entries/id/restore",
                     f"{public}/time-entries/id/nested/approve", f"{public}/time-entries//submit",
                     *[f"{public}/time-entries/{entry}/submit" for entry in (
                         ".", "..", ".first", "..first", "-first", "_first", "last.", "last-", "last_",
                         "élément", "%2F", "%2E%2E", "a" * 257,
                     )]):
            with self.subTest(path=path):
                self.assertEqual(reached(path), 0)

    def test_project_staging_refuses_incomplete_or_invalid_provider_inputs(self):
        for path, invalid in (
            (("projectWorkflow", "tenantId"), ""), (("projectWorkflow", "tenantId"), "*"),
            (("projectWorkflow", "projectId"), " "),
            (("projectWorkflow", "approverPartyIds"), []),
            (("projectWorkflow", "approverPartyIds"), ["fixture-approver", "fixture-approver"]),
            (("projectWorkflow", "evidencePolicy", "legalHoldPolicyConfigured"), False),
            (("projectWorkflow", "evidencePolicy", "tenantRetentionOverridePolicyConfigured"), False),
            (("projectWorkflow", "evidencePolicy", "commentSensitivityPolicyConfigured"), False),
            (("projectWorkflow", "authorityGatewayEndpoint"), "https://eventstore.fixture.invalid/external"),
            (("projectWorkflow", "authorityGatewayEndpoint"), "https://user:pass@fixture.invalid"),
            (("projectWorkflow", "authorityClient", "authority"), "http://identity.fixture.invalid/realm"),
            (("projectWorkflow", "authorityClient", "tokenEndpoint"), "https://identity.fixture.invalid/other/token"),
            (("projectWorkflow", "authorityClient", "tokenEndpoint"), "https://other.fixture.invalid/realm/token"),
            (("projectWorkflow", "authorityClient", "secretName"), ""),
            (("projectWorkflow", "authorityClient", "secretName"), "fixture-client-reference"),
            (("projectWorkflow", "authorityClient", "clientSecret"), "must-not-be-rendered"),
            (("projectWorkflow", "routeCatalog", "stateKey"), ""),
            (("projectWorkflow", "routeCatalog", "stateStore"), "timesheets-readmodels"),
            (("projectWorkflow", "routeCatalog", "stateStore"), "catalog.example"),
            (("projectWorkflow", "routeCatalog", "stateStore"), "a" * 64),
            (("identity", "workloadAllowedAlgorithms"), ["HS256"]),
        ):
            with self.subTest(path=path, invalid=invalid):
                values = copy.deepcopy(PROJECT_APPLICATION)
                item = values
                for segment in path[:-1]:
                    item = item[segment]
                item[path[-1]] = invalid
                self.render(values, succeeds=False)

    def test_project_https_coordinates_refuse_unusable_ports_and_path_normalization(self):
        values = copy.deepcopy(PROJECT_APPLICATION)
        workflow = values["projectWorkflow"]
        client = workflow["authorityClient"]
        workflow["authorityGatewayEndpoint"] = "https://eventstore.fixture.invalid:1/"
        client["authority"] = "https://identity.fixture.invalid:65535/realm.v1"
        client["tokenEndpoint"] = "https://identity.fixture.invalid:65535/realm.v1/token"
        self.render(values)

        for port in (0, 65536):
            with self.subTest(gateway_port=port):
                refused = copy.deepcopy(values)
                refused["projectWorkflow"]["authorityGatewayEndpoint"] = f"https://eventstore.fixture.invalid:{port}"
                self.render(refused, succeeds=False)
            with self.subTest(authority_port=port):
                refused = copy.deepcopy(values)
                client = refused["projectWorkflow"]["authorityClient"]
                client["authority"] = f"https://identity.fixture.invalid:{port}/realm"
                client["tokenEndpoint"] = client["authority"] + "/token"
                self.render(refused, succeeds=False)

        realm = "https://identity.fixture.invalid/realm"
        for unsafe_path in ("/./token", "/../token", "/%2E%2e/token", "/.%2e/token", "/%252e%252e/token",
                            "/%2F/token", "/%5C/token", "/\\token", "/%zz/token"):
            with self.subTest(path=unsafe_path):
                refused = copy.deepcopy(PROJECT_APPLICATION)
                refused["projectWorkflow"]["authorityClient"]["tokenEndpoint"] = realm + unsafe_path
                self.render(refused, succeeds=False)
        refused = copy.deepcopy(PROJECT_APPLICATION)
        client = refused["projectWorkflow"]["authorityClient"]
        client["authority"] = realm + "/../other"
        client["tokenEndpoint"] = client["authority"] + "/token"
        self.render(refused, succeeds=False)

    def test_project_ingress_requires_retained_evidence_and_recovers_closed(self):
        for missing in PROJECT_APPLICATION["ingress"]["projectRelease"]:
            with self.subTest(missing=missing):
                values = copy.deepcopy(PROJECT_APPLICATION)
                del values["ingress"]["projectRelease"][missing]
                self.render(values, succeeds=False)
        values = copy.deepcopy(PROJECT_APPLICATION)
        values["ingress"]["projectRelease"] = {}
        values["ingress"]["enabled"] = False
        prepared = self.render(values)
        self.assertNotIn("HTTPRoute", {item["kind"] for item in prepared})
        self.assertEqual(next(item for item in prepared if item["kind"] == "Deployment")["spec"]["replicas"], 1)

        values["ingress"]["enabled"] = True
        for mode in ("recovery", "remove-workloads"):
            with self.subTest(mode=mode):
                documents = self.render(dict(values, mode=mode))
                kinds = {item["kind"] for item in documents}
                self.assertNotIn("HTTPRoute", kinds)
                self.assertEqual({item["metadata"]["name"] for item in documents if item["kind"] == "Service"},
                                 {"timesheets-public", "timesheets-internal"})
                if mode == "recovery":
                    self.assertEqual(next(item for item in documents if item["kind"] == "Deployment")["spec"]["replicas"], 0)
                else:
                    self.assertNotIn("Deployment", kinds)

    def test_project_environment_keeps_runner_private_and_registers_exact_scope(self):
        documents = self.render(PROJECT_ENVIRONMENT, environment=True)
        self.assertFalse({"Secret", "Deployment", "HTTPRoute", "Subscription"} & {item["kind"] for item in documents})
        network = next(item["spec"] for item in documents if item["kind"] == "NetworkPolicy")
        legacy = self.render(ENVIRONMENT, environment=True)
        legacy_network = next(item["spec"] for item in legacy if item["kind"] == "NetworkPolicy")
        self.assertEqual(network["ingress"][:2], legacy_network["ingress"])
        self.assertEqual(network["egress"], PROJECT_ENVIRONMENT["network"]["egress"])
        self.assertEqual(next(item for item in documents if item["kind"] == "Component"),
                         next(item for item in legacy if item["kind"] == "Component"))
        self.assertEqual(sum(item["kind"] == "Component" for item in documents), 1)
        for rendered, expected_names in (
            (legacy, ["fixture-redis-credential"]),
            (documents, ["fixture-redis-credential", "fixture-catalog-credential"]),
        ):
            role = next(item for item in rendered if item["kind"] == "Role")
            self.assertEqual(role["rules"], [{
                "apiGroups": [""], "resources": ["secrets"], "resourceNames": expected_names, "verbs": ["get"],
            }])
            configuration = next(item["spec"] for item in rendered if item["kind"] == "Configuration")
            self.assertEqual(configuration["secrets"]["scopes"], [{
                "storeName": "kubernetes", "defaultAccess": "deny", "allowedSecrets": expected_names,
            }])
            self.assertEqual(configuration["accessControl"], next(
                item["spec"]["accessControl"] for item in legacy if item["kind"] == "Configuration"
            ))
        self.assertEqual(network["ingress"][2:], [{
            "from": [{
                "namespaceSelector": {"matchLabels": {"kubernetes.io/metadata.name": "fixture-runner-ns"}},
                "podSelector": {"matchLabels": {"app.kubernetes.io/name": "fixture-sdk-proxy"}},
            }],
            "ports": [{"protocol": "TCP", "port": 8081}],
        }])
        config = next(item for item in documents if item["kind"] == "ConfigMap")
        self.assertEqual(config["metadata"]["labels"]["hexalith.com/layer"], "environment")
        gateway = json.loads(config["data"]["gateway-settings.json"])
        registrations = gateway["EventStore"]["DomainServices"]["Registrations"]
        self.assertEqual(registrations, {"fixture-tenant|timesheets|v1": {
            "TenantId": "fixture-tenant", "Domain": "timesheets", "Version": "v1", "AppId": "timesheets",
            "MethodName": "process",
        }})
        self.assertEqual(gateway["Authentication"], {
            "DaprInternal": {"AllowedCallers": ["timesheets"]},
            "QueryAuthority": {"RequiredQueries": {
                "projects": ["Hexalith.Projects.Queries.GetProject.v1"],
                "timesheets": ["QueryApprovedTimeLedger"],
            }},
        })
        catalog = yaml.safe_load(config["data"]["catalog-requirements.yaml"])
        self.assertEqual(catalog["profile"], "Production")
        self.assertEqual(catalog["tenantId"], PROJECT_APPLICATION["projectWorkflow"]["tenantId"])
        self.assertEqual(catalog["projectId"], PROJECT_APPLICATION["projectWorkflow"]["projectId"])
        self.assertEqual(catalog["negativeTenantId"], "fixture-second-tenant")
        self.assertEqual((catalog["appId"], catalog["contractVersion"], catalog["credentialKind"]),
                         ("timesheets", "v1", "workload"))
        receivers = catalog["receivers"]
        self.assertEqual(len(receivers), 7)
        self.assertEqual({(item["routeId"], item["kind"], item["method"]) for item in receivers}, {
            ("timesheets-commit-project-time-entry-record", "command", "process"),
            ("timesheets-commit-project-time-entry-submit", "command", "process"),
            ("timesheets-commit-project-time-entry-approve", "command", "process"),
            ("timesheets-commit-project-time-entry-correct", "command", "process"),
            ("timesheets-query-approved-time-ledger", "query", "query"),
            ("timesheets-approved-time-ledger", "projection", "project/v2"),
            ("timesheets-tenant-activity-type-catalog", "projection", "project/v2"),
        })
        self.assertEqual({item["resolverTenantPattern"] for item in receivers}, {catalog["tenantId"]})
        self.assertNotIn(f"{catalog['negativeTenantId']}|timesheets|v1", registrations)
        query = next(item for item in receivers if item["kind"] == "query")
        self.assertEqual(query["messageType"], "QueryApprovedTimeLedger")
        self.assertTrue(query["requiresDelegatedContext"])
        self.assertEqual({item["routeId"]: item["projectionType"] for item in receivers if item["kind"] == "projection"},
                         {"timesheets-approved-time-ledger": "approved-time-ledger",
                          "timesheets-tenant-activity-type-catalog": "tenant-activity-type-catalog"})
        self.assertCountEqual(catalog["requiredOpeningGenerations"], ["approved-time-ledger", "tenant-activity-type-catalog"])
        self.assertEqual(catalog["requiredGatewayWorkload"], {
            "caller": "timesheets",
            "audience": "eventstore",
            "tenantId": catalog["tenantId"],
            "domain": "timesheets",
            "operations": [
                {"method": "POST", "path": "/api/v1/commands/workload", "scope": "eventstore:command-submit"},
                {"method": "GET", "path": "/api/v1/commands/status/workload/{tenant}/{messageId}",
                 "scope": "eventstore:command-status"},
            ],
        })
        self.assertCountEqual(catalog["requiredAuthorityQueries"], [
            {"routeId": "tenants-get-user-tenants"},
            {"domain": "party", "messageType": "PartyDetail", "projectionType": "party-detail"},
            {"domain": "projects", "messageType": "Hexalith.Projects.Queries.GetProject.v1",
             "requiresDelegatedContext": True},
        ])

    def test_project_environment_refuses_unbound_negative_tenant_and_runner(self):
        for field, invalid in (("negativeTenantId", ""), ("negativeTenantId", "fixture-tenant"),
                               ("tenantId", "*"), ("projectId", ""),
                               ("catalogStateSecretName", ""),
                               ("catalogStateSecretName", "fixture-redis-credential"),
                               ("catalogStateSecretName", "wrong..namespace"),
                               ("runner", {"namespace": "fixture-runner-ns", "podLabels": {}}),
                               ("runner", {"namespace": "fixture-ingress", "podLabels": {"app": "runner"}})):
            with self.subTest(field=field, invalid=invalid):
                values = copy.deepcopy(PROJECT_ENVIRONMENT)
                values["projectWorkflow"][field] = invalid
                self.render(values, environment=True, succeeds=False)

    def test_project_environment_rejects_invalid_proxy_label_keys_and_values(self):
        for invalid_labels in ({"invalid label": "proxy"}, {"UPPER.invalid/proxy": "proxy"},
                               {"a" * 254 + "/proxy": "proxy"}, {"fixture.invalid/" + "a" * 64: "proxy"},
                               {"app": "-proxy"}, {"app": "proxy/"}, {"app": "a" * 64}):
            with self.subTest(labels=invalid_labels):
                values = copy.deepcopy(PROJECT_ENVIRONMENT)
                values["projectWorkflow"]["runner"]["podLabels"] = invalid_labels
                self.render(values, environment=True, succeeds=False)

    def test_retained_package_renders_the_same_objects_as_its_source(self):
        for chart, values in (("chart", APPLICATION), ("environment-chart", ENVIRONMENT),
                              ("chart", PROJECT_APPLICATION), ("environment-chart", PROJECT_ENVIRONMENT)):
            with self.subTest(chart=chart, profile=values.get("profile")), tempfile.TemporaryDirectory(prefix="timesheets-package-") as temporary:
                root = Path(temporary)
                values_path = root / "fixture-values.json"
                values_path.write_text(json.dumps(values), encoding="utf-8")
                package = subprocess.run([HELM, "package", str(HERE / chart), "--destination", str(root)],
                                         capture_output=True, text=True, timeout=30, check=False)
                self.assertEqual(package.returncode, 0, package.stderr)
                archives = list(root.glob("*.tgz"))
                self.assertEqual(len(archives), 1)
                rendered = subprocess.run([HELM, "template", "hexalith-platform", str(archives[0]), "--namespace", "hexalith-staging",
                                          "--values", str(values_path)], capture_output=True, text=True, timeout=30, check=False)
                self.assertEqual(rendered.returncode, 0, rendered.stderr)
                archived_objects = [document for document in yaml.safe_load_all(rendered.stdout) if document]
                self.assertEqual(archived_objects, self.render(values, environment=chart == "environment-chart"))


if __name__ == "__main__":
    unittest.main()
