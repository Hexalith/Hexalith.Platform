"""Offline-only checks. All HTTP calls terminate in Realm.request."""
import copy
import io
import unittest
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import asdict, replace
from unittest.mock import patch

import enrollment
import keycloak_admin as kc
import recovery
from decision_fixtures import RUN, SUBJECT, uid, write
from enrollment import WorksRegistryRemoval, enroll, observe, read_registry_start, remove
from enrollment_fixtures import CERTS, CREATE, DISCOVERY, EXECUTIONS, PREFIX, SPI, USER, simulation


_IMPORT = [("PUT", "/users/profile"), ("POST", "/partialImport")]


def lost():
    raise TimeoutError("private-response")


class EnrollmentTests(unittest.TestCase):
    def setUp(self):
        self.realm, self.other, self.switch = self.enterContext(simulation())
        self.resource = self.realm.resource
        self.records = self.realm.records

    def start(self):
        observed = enroll(RUN, 1)
        self.assertIsNotNone(observed)
        self.assertIsNone(observed.ActiveDirectSession)
        self.realm.login()
        self.assertIsNotNone(self.realm.read())
        return observed.Selection

    def retire(self):
        self.assertTrue(remove(self.resource))
        self.assertEqual(observe(self.resource), WorksRegistryRemoval(
            self.resource, SessionsRevoked=True, GrantsRemoved=True, SubjectRemoved=True))

    def test_both_starts_same_subject_fresh_everything_else(self):
        self.assertIsNone(enroll(RUN, 2))
        self.assertIsNone(enroll(RUN, True))
        first = self.start()
        self.assertIsNone(enroll(RUN, 1))
        self.assertIsNone(enroll(RUN, 2))
        self.assertTrue(remove(self.resource))
        self.assertIsNone(enroll(RUN, 2))
        self.assertTrue(observe(self.resource).SessionsRevoked)
        self.switch()
        second = enroll(RUN, 2).Selection
        self.assertEqual(first.Run, second.Run)
        self.assertEqual(first.Run.Subject, SUBJECT)
        self.assertEqual(len({first.EnrollmentId, first.RealmInstance, second.EnrollmentId, second.RealmInstance}), 4)
        self.assertTrue(first.SigningKey != second.SigningKey)
        self.assertTrue({first.TaskId, first.ParentId, first.ChildId}.isdisjoint(
            {second.TaskId, second.ParentId, second.ChildId}))
        self.assertIsNone(self.realm.read(False))
        self.other.login()
        self.assertIsNone(read_registry_start(second.EnrollmentId, second.RealmInstance, self.realm.session))
        self.assertEqual(self.other.read().ActiveDirectSession, self.other.session)
        requests = len(self.other.requests)
        self.retire()
        self.assertEqual(len(self.other.requests), requests)
        self.assertIsNone(enroll(RUN, 2))
        self.assertIsNone(enroll(RUN, 3))
        self.assertTrue(remove(self.other.resource))
        self.assertTrue(observe(self.other.resource).GrantsRemoved)

    def test_recreation_rejects_reuse_before_contact(self):
        for key in ("enrollment", "realm", "signingKey", "secret", "clientId", "interactiveDigest"):
            with self.subTest(key=key), simulation() as (first, second, switch):
                self.assertTrue(enroll(RUN, 1))
                switch()
                second.handoff[key] = first.handoff[key]
                second.publish()
                with patch.object(enrollment, "_current", wraps=enrollment._current) as current:
                    self.assertIsNone(enroll(RUN, 2))
                    current.assert_called_once_with(RUN, 2)
                self.assertFalse(second.requests)

    def test_new_signed_decisions_cannot_continue_the_same_run(self):
        self.start()
        self.retire()
        self.switch()
        self.realm.sample.advance()
        from operator_service import _digest
        self.other.handoff["runDigest"] = _digest(self.realm.sample.read().serialize())
        self.other.publish()
        self.assertIsNone(enroll(RUN, 2))
        self.assertFalse(self.other.requests)

    def test_bootstrap_or_mapping_mismatch_precedes_any_mutation(self):
        for key, value in {
            "subjectRef": uid(999), "subject": uid(999), "principal": SUBJECT, "operatorRef": uid(111),
            "issuer": "http://127.0.0.1:19090/realms/master", "client": "folders-probe",
            "selectionDigest": "0" * 64, "runDigest": "0" * 64, "scopeRef": uid(7),
            "enrollmentRef": uid(900), "placeholder": "plain", "version": "26.6.3",
            "interactiveDigest": "1" * 64, "number": True, SPI: "*", "unknown": 1,
        }.items():
            with self.subTest(field=key), simulation() as (realm, _, _):
                realm.handoff[key] = value
                realm.publish()
                with patch.object(enrollment, "_current", wraps=enrollment._current) as current:
                    self.assertIsNone(enroll(RUN, 1))
                    current.assert_called_once_with(RUN, 1)
                self.assertFalse(realm.requests)
                self.assertFalse(list(enrollment._STATE.iterdir()))
        self.realm.sample.mapping["subjectRef"] = uid(999)
        self.realm.sample.write_inputs()
        self.assertIsNone(enroll(RUN, 1))
        self.assertFalse(self.realm.requests)
        self.assertFalse(list(enrollment._STATE.iterdir()))

    def test_unsafe_owner_input_is_never_used(self):
        for link in (False, True):
            with self.subTest(link=link), simulation() as (realm, _, _):
                path = realm.boot / "handoff-1.json"
                if link:
                    path.symlink_to(path.rename(realm.boot / "copy"))
                else:
                    path.chmod(0o644)
                with patch.object(recovery, "_secret", wraps=recovery._secret) as check:
                    self.assertIsNone(enroll(RUN, 1))
                    check.assert_any_call(0, "handoff")
                self.assertFalse(realm.requests)

    def test_capability_is_realm_and_operator_only(self):
        cases = [{name: value} for name, value in {
            "iss": "http://127.0.0.1:19090/realms/master", "aud": ["realm-management", "other"],
            "sub": SUBJECT, "azp": "works", "scope": "offline_access", "exp": self.realm.now,
            "act": {}, "realm_access": {"roles": ["admin"]}, "resource_access": {"master": {}},
        }.items()]
        for roles in (kc._ADMIN_ROLES - {"view-identity-providers"}, kc._ADMIN_ROLES | {"manage-identity-providers"}):
            cases.append({"resource_access": {"realm-management": {"roles": sorted(roles)}}})
        for case in [*cases, {}]:
            with self.subTest(field=next(iter(case), "signer")), simulation() as (realm, other, _):
                if not case:
                    realm.private = other.private
                realm.authorize(**case)
                self.assertIsNone(enroll(RUN, 1))
                self.assertEqual(realm.requests, [("GET", DISCOVERY), ("GET", CERTS)])

    def test_key_issuer_or_client_drift_and_foreign_accounts_block_import(self):
        for path, keys, value in [
            (DISCOVERY, ("issuer",), "https://foreign"),
            (DISCOVERY, ("jwks_uri",), "http://127.0.0.1:19090/realms/master"),
            (CERTS, ("keys", 0, "n"), self.other.records[CERTS]["keys"][0]["n"]),
            (CERTS, ("keys", 0, "alg"), "RS512"),
            ("/keys", ("active", "RS256"), "other"),
            ("/keys", ("keys", 0, "use"), "ENC"),
            ("", ("id",), uid(900)), ("", ("refreshTokenMaxReuse",), 1),
            ("", ("accessTokenLifespan",), 301), ("", ("eventsEnabled",), False),
            (self.realm.ui + "/client-secret", ("value",), self.other.handoff["secret"]),
            (self.realm.search, (), [{"id": uid(900)}]),
            (USER, (), {"id": SUBJECT, "username": "folders-probe"}),
        ]:
            with self.subTest(key=keys), simulation() as (realm, _, _):
                record = realm.records
                for key in (path, *keys)[:-1]:
                    record = record[key]
                record[(path, *keys)[-1]] = value
                self.assertIsNone(enroll(RUN, 1))
                self.assertIn(("GET", path), realm.requests)
                self.assertFalse(realm.mutations)

    def test_import_conflict_never_entitles_cleanup_to_the_colliding_identity(self):
        self.realm.failures["POST", "/partialImport"] = ({"error": "collision"}, 409)
        self.assertIsNone(enroll(RUN, 1))
        account = {"id": SUBJECT, "username": self.realm.username}
        self.records[USER] = account
        self.records[self.realm.search] = [account]
        self.assertFalse(remove(self.resource))
        self.assertEqual(observe(self.resource), WorksRegistryRemoval(self.resource))
        self.assertEqual(self.realm.mutations, _IMPORT)

    def test_lost_conflict_requires_independent_creation_proof_before_removal(self):
        self.realm.failures["POST", "/partialImport"] = ({"error": "collision"}, 409)
        self.realm.after["POST", "/partialImport"] = lost
        self.assertIsNone(enroll(RUN, 1))
        account = {"id": SUBJECT, "username": self.realm.username, "createdTimestamp": self.realm.now * 1000}
        self.records[USER] = account
        self.records[self.realm.search] = [account]
        self.assertFalse(remove(self.resource))
        self.assertEqual(self.realm.mutations, _IMPORT)
        self.assertEqual(observe(self.resource), WorksRegistryRemoval(self.resource))

    def test_unproven_create_never_permits_logout_or_deletion(self):
        self.start()
        event = self.records[CREATE][0]
        for obj, key, value in [
            (self.records, CREATE, [event, event]), (event, "error", "rejected"),
            (event, "operationType", "UPDATE"), (event, "resourcePath", "users/" + uid(999)),
            (event, "realmId", uid(991)), (event, "time", 1),
            (event, "representation", event["representation"].replace(self.realm.username, "other")),
            (event["authDetails"], "userId", uid(999)), (event["authDetails"], "realmId", uid(999)),
            (event["authDetails"], "clientId", self.realm.client), (self.records[USER], "createdTimestamp", 1),
        ]:
            with self.subTest(key=key), patch.dict(obj, {key: value}):
                self.assertFalse(remove(self.resource))
        self.assertEqual(self.realm.mutations, _IMPORT + [("PUT", USER + "/reset-password")])
        self.retire()

    def test_wrong_subject_returned_by_import_blocks_password_and_deletion(self):
        def changed():
            self.records[USER]["id"] = uid(900)
        self.realm.after["POST", "/partialImport"] = changed
        self.assertIsNone(enroll(RUN, 1))
        self.assertFalse(remove(self.resource))
        self.assertEqual(self.realm.mutations, _IMPORT)
        self.assertEqual(observe(self.resource), WorksRegistryRemoval(self.resource))

    def test_only_extend_the_exact_standard_profile_and_preserve_existing_fields(self):
        initial = copy.deepcopy(self.records["/users/profile"])
        attrs = initial["attributes"]
        for profile in (
            initial | {"attributes": attrs[:-1]},
            initial | {"attributes": attrs + [{"name": PREFIX + "tenant"}]},
            initial | {"attributes": [attrs[0] | {"permissions": {}}, *attrs[1:]]},
            initial | {"unmanagedAttributePolicy": "ENABLED"},
        ):
            with patch.dict(self.records, {"/users/profile": profile}):
                self.assertIsNone(enroll(RUN, 1))
        self.assertFalse(self.realm.mutations)
        self.start()
        installed = self.records["/users/profile"]
        self.assertEqual(installed["groups"], initial["groups"])
        self.assertEqual(installed["attributes"][:4], attrs)
        self.assertEqual([a["name"] for a in installed["attributes"][4:]],
                         [PREFIX + suffix for suffix in ("tenant", "domain", "permission")])
        self.assertEqual(self.realm.mutations[:2], _IMPORT)

    def test_withdrawal_during_final_profile_get_prevents_put(self):
        def withdraw():
            if self.realm.requests.count(("GET", "/users/profile")) == 2:
                self.realm.sample.advance("WITHDRAWN")
        self.realm.after["GET", "/users/profile"] = withdraw
        self.assertIsNone(enroll(RUN, 1))
        self.assertEqual(self.realm.requests.count(("GET", "/users/profile")), 2)
        self.assertFalse(self.realm.mutations)

    def test_profile_put_success_needs_independent_readback_before_import(self):
        self.realm.after["PUT", "/users/profile"] = lambda: self.records["/users/profile"]["attributes"].pop()
        self.assertIsNone(enroll(RUN, 1))
        self.assertEqual(self.realm.mutations, _IMPORT[:1])
        account = {"id": SUBJECT, "username": self.realm.username, "createdTimestamp": self.realm.now * 1000}
        self.records[USER] = account
        self.records[self.realm.search] = [account]
        self.assertFalse(remove(self.resource))
        self.assertEqual(self.realm.mutations, _IMPORT[:1])

    def test_exact_managed_profile_needs_no_write(self):
        self.records["/users/profile"]["attributes"].extend(copy.deepcopy(kc._MANAGED))
        self.start()
        self.assertNotIn(("PUT", "/users/profile"), self.realm.mutations)

    def test_effective_profile_and_exact_mappers_rechecked_after_login(self):
        self.start()
        ui = self.records[self.realm.ui]
        attr = self.records["/users/profile"]["attributes"][5]
        cases = [
            (attr["permissions"], "edit", ["user", "admin"]), (attr, "multivalued", False),
            (self.records["/users/profile"], "unmanagedAttributePolicy", "ENABLED"),
            (self.records["/users/profile"], "attributes", []),
            (ui, "redirectUris", ["*"]), (ui, "defaultClientScopes", ["basic", "roles"]),
            (ui, "webOrigins", ["*"]), (ui, "webOrigins", ["https://other"]),
            (ui, "webOrigins", ["https://registry-ui.works.test", "https://other"]),
            (ui, "fullScopeAllowed", True), (ui, "directAccessGrantsEnabled", True),
            (ui, "serviceAccountsEnabled", True), (ui, "implicitFlowEnabled", True),
            (ui["attributes"], "pkce.code.challenge.method", "plain"),
            (ui["attributes"], "standard.token.exchange.enabled", "true"),
            (ui["attributes"], "oidc.ciba.grant.enabled", "true"),
            (ui["attributes"], "oauth2.device.authorization.grant.enabled", "true"),
            (ui, "protocolMappers", ui["protocolMappers"] * 2),
            (ui["protocolMappers"][0]["config"], "claim.value", "agent"),
            (ui["protocolMappers"][1]["config"], "included.custom.audience", "other"),
            (ui["protocolMappers"][2]["config"], "aggregate.attrs", "true"),
            (ui["protocolMappers"][3]["config"], "id.token.claim", "true"),
            (ui["protocolMappers"][4]["config"], "userinfo.token.claim", "true"),
            (ui["protocolMappers"][4]["config"], "introspection.token.claim", "true"),
            (self.records, self.realm.ui + "/optional-client-scopes", [{"name": "offline_access"}]),
            (self.records, self.realm.ui + "/scope-mappings", {"realmMappings": [{}]}),
            (self.records[self.realm.basic], "protocolMappers", ui["protocolMappers"]),
            (self.records[self.realm.basic]["attributes"], "include.in.token.scope", "true"),
        ]
        for obj, key, value in cases:
            with self.subTest(key=key), patch.dict(obj, {key: value}):
                self.assertIsNone(self.realm.read())
        with patch.dict(ui, {"webOrigins": []}):
            self.assertIsNotNone(self.realm.read())
            del ui["webOrigins"]
            self.assertIsNotNone(self.realm.read())

    def test_current_user_inheritance_and_credentials_rechecked_without_token_changes(self):
        for path, keys, value in [
            (USER, ("enabled",), False), (USER, ("serviceAccountClientId",), "works"),
            (USER, ("federationLink",), "broker"), (USER, ("requiredActions",), ["UPDATE_PASSWORD"]),
            (USER, ("attributes", PREFIX + "tenant"), ["foreign"]),
            (USER, ("attributes", PREFIX + "domain"), ["work", "work"]),
            (USER, ("attributes", PREFIX + "permission"), ["*"]),
            (USER, ("attributes", "foreign"), ["admin"]),
            (self.realm.search, (), None),
            (USER + "/groups", (), [{"name": "extra"}]),
            (USER + "/federated-identity", (), [{}]), (USER + "/consents", (), [{}]),
            (USER + "/role-mappings", (), {"clientMappings": {"realm-management": {}}}),
            (USER + "/role-mappings/realm/composite", (), [{"name": "offline_access"}]),
            (USER + "/role-mappings/clients/" + self.realm.client + "/composite", (), [{}]),
            (USER + "/offline-sessions/" + self.realm.client, (), [{}]),
            (USER + "/credentials", (0, "id"), uid(999)),
        ]:
            with self.subTest(key=keys), simulation() as (realm, _, _):
                self.assertTrue(enroll(RUN, 1))
                realm.login()
                realm.requests.clear()
                record = realm.records
                for key in (path, *keys)[:-1]:
                    record = record[key]
                record[(path, *keys)[-1]] = value if value is not None else realm.records[realm.search] * 2
                self.assertIsNone(realm.read())
                self.assertIn(("GET", path), realm.requests)

    def test_restored_ownership_mismatch_stays_quarantined_but_wrong_session_does_not(self):
        for field in ("issuer", "realm", "client", "subject", "creator", "credential"):
            with self.subTest(field=field), simulation() as (realm, _, _):
                self.assertTrue(enroll(RUN, 1))
                realm.login()
                self.assertIsNone(read_registry_start(realm.resource.EnrollmentId, realm.resource.RealmInstance, uid(993)))
                self.assertTrue(realm.read())
                records = realm.records
                obj, key = {
                    "issuer": (records[DISCOVERY], "issuer"), "realm": (records[""], "id"),
                    "client": (records[realm.ui], "id"), "subject": (records[USER], "id"),
                    "creator": (records[CREATE][0]["authDetails"], "userId"),
                    "credential": (records[USER + "/credentials"][0], "id"),
                }[field]
                with patch.dict(obj, {key: uid(997)}):
                    self.assertIsNone(realm.read())
                with recovery.locked() as journal:
                    self.assertEqual(journal.data["phase"], "quarantine")
                self.assertIsNone(realm.read())

    def test_matching_membership_alone_never_confirms_direct_login(self):
        self.start()
        live = self.records[USER + "/sessions"][0]
        login = self.records[self.realm.events][0]
        details = login["details"]
        self.assertIsNone(read_registry_start(self.resource.EnrollmentId, self.resource.RealmInstance, uid(999)))
        for obj, key, value in [
            (self.records, self.realm.events, []), (self.records, self.realm.events, [login, login]),
            (login, "type", "LOGIN_ERROR"), (login, "error", "rejected"), (login, "userId", uid(900)),
            (login, "clientId", "works"), (login, "realmId", uid(901)), (login, "sessionId", uid(902)),
            (login, "time", 1), (details, "auth_method", "broker"), (details, "auth_type", "password"),
            (details, "response_mode", "query"), (details, "redirect_uri", "https://other"),
            (details, "impersonator", uid(999)), (details, "identity_provider", "unknown"),
            (details, "grant_type", "token-exchange"), (details, "selected_credential_id", uid(999)),
            (details, "credential_type", "otp"), (details, "code_id", uid(999)),
            (self.records, USER + "/sessions", []), (self.records, USER + "/sessions", [live, live]),
            (live, "id", uid(990)), (live, "userId", uid(991)), (live, "transientUser", True),
            (live, "clients", {uid(999): "works-registry-ui"}), (live, "rememberMe", True),
            (live, "start", 1), (self.records[""], "notBefore", self.realm.now + 1),
        ]:
            with self.subTest(key=key), patch.dict(obj, {key: value}):
                self.assertIsNone(self.realm.read())
        self.assertIsNone(self.realm.read(False).ActiveDirectSession)

    def test_direct_login_requires_new_session_and_unmodified_builtin_browser_flow(self):
        self.start()
        execution = self.records[EXECUTIONS]
        for obj, key, value in [
            (self.records[""], "browserFlow", "other"), (self.records[""], "organizationsEnabled", True),
            (self.records["/authentication/flows"][0], "builtIn", False),
            (self.records, "/identity-provider/instances", [{"alias": "other"}]),
            (execution[8], "requirement", "ALTERNATIVE"), (execution[8], "providerId", "custom"),
            (execution[1], "requirement", "ALTERNATIVE"), (execution[2], "authenticationConfig", uid(901)),
            (self.records, EXECUTIONS, execution[:8] + execution[9:]),
            (self.records, EXECUTIONS, execution + [{"providerId": "unknown"}]),
        ]:
            with self.subTest(key=key), patch.dict(obj, {key: value}):
                self.assertIsNone(self.realm.read())
        del self.records[self.realm.events][0]["details"]["code_id"]
        self.assertIsNone(self.realm.read())

    def test_relogin_uses_only_unique_current_session_and_complete_history(self):
        self.start()
        old = self.realm.session
        self.realm.login()
        history = self.records[self.realm.events]
        self.assertEqual(len(history), 2)
        self.assertEqual(self.realm.read().ActiveDirectSession, self.realm.session)
        self.assertIsNone(read_registry_start(self.resource.EnrollmentId, self.resource.RealmInstance, old))
        with patch.dict(self.records, {self.realm.events: history + [history[0]]}):
            self.assertIsNone(self.realm.read())
        with patch.dict(self.records, {self.realm.events: history + [history[1]] * 31}):
            self.assertIsNone(self.realm.read())

    def test_subject_revocation_after_session_start(self):
        self.start()
        self.realm.now += 3
        self.records[USER]["notBefore"] = self.realm.now - 1
        self.assertIsNone(self.realm.read())

    def test_login_read_cannot_mask_concurrent_grant_or_policy_change(self):
        self.start()
        self.realm.after["GET", self.realm.events] = lambda: self.records[USER + "/groups"].append({})
        self.assertIsNone(self.realm.read())
        self.records[USER + "/groups"] = []
        self.realm.after["GET", self.realm.events] = lambda: self.records[self.realm.ui].update(fullScopeAllowed=True)
        self.assertIsNone(self.realm.read())

    def test_outage_redirect_truncation_or_duplicate_json_never_reuses_previous_observation(self):
        self.start()
        for payload in (({}, 302), ({}, 500), (b"{", 200), (b" " * 262145, 200),
                        (b'{"enabled":true,"enabled":false}', 200)):
            self.realm.failures["GET", USER] = payload
            self.assertIsNone(self.realm.read())
        self.realm.failures.clear()
        self.realm.after["GET", self.realm.events] = lost
        self.assertIsNone(self.realm.read())

    def test_decision_withdrawn_during_read_and_expiry_do_not_block_cleanup(self):
        self.start()
        self.realm.after["GET", self.realm.events] = lambda: self.realm.sample.advance("WITHDRAWN")
        self.assertIsNone(self.realm.read())
        self.assertIsNone(self.realm.read(False))
        self.realm.now += 3600
        (self.realm.boot / "handoff-1.json").unlink()
        (self.realm.boot / "interactive-1").unlink()
        self.retire()

    def test_decision_withdrawn_during_preflight_prevents_import(self):
        self.realm.after["GET", self.realm.search] = lambda: self.realm.sample.advance("WITHDRAWN")
        self.assertIsNone(enroll(RUN, 1))
        self.assertFalse(self.realm.mutations)
        self.assertIsNone(self.realm.read(False))

    def test_lost_import_response_leaves_fenced_inventory_and_no_second_import(self):
        self.realm.after["POST", "/partialImport"] = lost
        self.assertIsNone(enroll(RUN, 1))
        self.assertIn(USER, self.records)
        self.assertIsNone(enroll(RUN, 1))
        self.assertIsNone(self.realm.read(False))
        self.assertEqual(self.realm.mutations, _IMPORT)
        self.retire()
        self.assertIsNone(enroll(RUN, 2))

    def test_failure_after_import_withdraws_before_any_removal_retry(self):
        self.realm.failures["PUT", USER + "/reset-password"] = ({}, 500)
        self.assertIsNone(enroll(RUN, 1))
        self.assertIn(USER, self.records)
        self.realm.failures["POST", USER + "/logout"] = ({}, 500)
        self.assertFalse(remove(self.resource))
        self.assertEqual(observe(self.resource), WorksRegistryRemoval(self.resource))
        self.realm.failures.clear()
        self.retire()

    def test_foreign_resource_or_realm_cannot_be_removed(self):
        self.start()
        for field in asdict(self.resource):
            foreign = replace(self.resource, **{field: uid(900)})
            self.assertFalse(remove(foreign))
            self.assertIsNone(observe(foreign))
        self.assertIsNotNone(self.realm.read())
        prior = len(self.realm.mutations)
        self.records[""]["id"] = uid(701)
        self.assertFalse(remove(self.resource))
        self.assertEqual(len(self.realm.mutations), prior)
        self.assertIsNone(self.realm.read())
        self.assertEqual(observe(self.resource), WorksRegistryRemoval(self.resource))

    def test_lost_delete_and_readback_duplicate_teardown_and_late_callback(self):
        self.start()
        self.realm.after["DELETE", USER] = lost
        self.assertFalse(remove(self.resource))
        self.assertNotIn(USER, self.records)
        self.realm.failures["GET", USER] = ({"error": "unknown"}, 404)
        self.assertEqual(observe(self.resource), WorksRegistryRemoval(self.resource))
        self.realm.failures.clear()
        sessions = self.realm.ui + "/user-sessions?first=0&max=1"
        self.realm.failures["GET", sessions] = ({}, 503)
        partial = WorksRegistryRemoval(self.resource, GrantsRemoved=True, SubjectRemoved=True)
        self.assertEqual(observe(self.resource), partial)
        self.assertIsNone(enroll(RUN, 2))
        self.realm.failures["GET", DISCOVERY] = ({}, 503)
        self.assertEqual(observe(self.resource), partial)
        self.realm.failures.clear()
        self.records[sessions] = [{"id": self.realm.session}]
        self.assertEqual(observe(self.resource), partial)
        self.records[sessions] = []
        self.realm.failures["GET", USER] = ({}, 503)
        self.assertEqual(observe(self.resource), partial)
        self.realm.failures.clear()
        self.retire()
        self.assertEqual(self.realm.mutations.count(("DELETE", USER)), 1)
        for path in self.realm.boot.iterdir():
            path.unlink()
        self.retire()
        path = enrollment._STATE / "1.retired"
        write(path, b"{")
        self.assertIsNone(observe(self.resource))
        self.assertFalse(remove(self.resource))

    def test_withdrawal_receipt_is_not_proof_of_removal(self):
        self.start()
        self.realm.failures["POST", USER + "/logout"] = ({}, 503)
        self.assertFalse(remove(self.resource))
        state = enrollment._STATE
        write(state / "1.retired", (state / "1.withdrawing").read_bytes())
        self.assertIsNone(observe(self.resource))
        self.assertIsNone(enroll(RUN, 2))
        self.assertIn(USER, self.records)

    def test_private_data_stays_out_of_refusals_and_credentials_out_of_inventory(self):
        stream = io.StringIO()
        with redirect_stdout(stream), redirect_stderr(stream):
            start = self.start()
            self.realm.failures["GET", USER] = ({"error": self.realm.password + self.realm.token}, 403)
            self.assertIsNone(self.realm.read())
            self.assertFalse(remove(self.resource))
            self.assertEqual(observe(self.resource), WorksRegistryRemoval(self.resource))
            self.assertTrue(SUBJECT not in repr(start))
        self.assertEqual(stream.getvalue(), "")
        journal = b"".join(p.read_bytes() for p in enrollment._STATE.iterdir())
        for private in (self.realm.token, self.realm.password, self.realm.handoff["secret"]):
            self.assertTrue(private.encode() not in journal)
