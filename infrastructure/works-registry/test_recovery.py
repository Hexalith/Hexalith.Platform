"""Inert timer, process, filesystem, peer and interruption exercises."""
import os
import subprocess
import unittest
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, replace
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from cryptography import x509

import enrollment
import peers
import recovery
from decision_fixtures import RUN, uid, write
from enrollment_fixtures import CREATE, USER, simulation
from test_peers import ENDPOINT, _certificates, _exchange, _frame, _request


def lost():
    raise TimeoutError("private-response")


def state():
    with recovery.locked() as journal:
        return journal.data


def metadata(nonce, path):
    key = recovery._file_id(path.stat())
    return f"{nonce}:{key['device']}:{key['inode']}"


def publish(realm, until="publish"):
    host = realm.host
    nonce = str(uuid4())
    staging = host.custody / ("access." + nonce.replace("-", ""))
    target = host.custody / "access"
    recovery.track(realm.resource, "stage", metadata(nonce, host.custody))
    if until == "intent":
        return staging
    fd = os.open(host.custody, os.O_TMPFILE | os.O_RDWR, 0o600)
    try:
        # A crash before acknowledgement leaves no name for a foreign file
        # to occupy. Pinning is performed by the observer via the real callback.
        if until == "open":
            return staging
        recovery.track(realm.resource, "created", metadata(nonce, Path(f"/proc/self/fd/{fd}")))
        if until == "anonymous":
            return staging
        directory = os.open(host.custody, os.O_DIRECTORY)
        try:
            os.link(f"/proc/self/fd/{fd}", staging.name, dst_dir_fd=directory, follow_symlinks=True)
        finally:
            os.close(directory)
        os.write(fd, b"inert")
    finally:
        os.close(fd)
    if until == "created":
        return staging
    staging.replace(target)
    if until == "rename":
        return target
    recovery.track(realm.resource, "publish", metadata(nonce, target))
    return target


class RecoveryTests(unittest.TestCase):
    def assert_closed(self, *realms):
        self.assertEqual(state()["phase"], "closed")
        for realm in realms:
            report = asdict(recovery.observe_all(realm.resource))
            self.assertTrue(report.pop("Resource") == asdict(realm.resource))
            self.assertEqual(len(report), 9)
            self.assertTrue(all(value is True for value in report.values()))

    def test_timer_and_separate_authorities_required_before_allocation_and_use(self):
        with simulation(prepared=False) as (first, second, _):
            host = first.host
            host.enabled = False
            with self.assertRaises(ValueError):
                recovery.arm(first.resource, second.resource, 700)
            self.assertIsNone(enrollment.enroll(RUN, 1))
            self.assertFalse(first.requests)
            host.enabled = True
            recovery.arm(first.resource, second.resource, 700)
            self.assertEqual(host.probes, {"probe-observer", "probe-recovery"})
            self.assertEqual(state()["binding"]["scopeRefs"], first.sample.selection["scopeRefs"])
            host.enabled = False
            with self.assertRaises(ValueError):
                host.allocate(first.resource, "writer")
            self.assertFalse(host.live)
        with simulation() as (first, _, _):
            self.assertIsNotNone(enrollment.enroll(RUN, 1))
            first.host.enabled = False
            self.assertIsNone(first.read(False))
            with self.assertRaises(ValueError):
                enrollment.confidential_bootstrap(first.resource)
            self.assertEqual(recovery.service(), 0)
            self.assert_closed(first)

    def test_worker_health_and_inert_dependency_import_required_for_arming(self):
        systemd = recovery._systemd
        root = Path(recovery.__file__).parent / "systemd"
        def status(command, **kwargs):
            self.assertLessEqual(kwargs["timeout"], 3)
            if command[0] == "/usr/bin/python3":
                self.assertIn("import recovery, enrollment, keycloak_admin, operator_service", command[-1])
                self.assertNotIn("recovery.service()", command[-1])
                if fault == "missing":
                    raise subprocess.CalledProcessError(1, command)
                return subprocess.CompletedProcess(command, 0)
            unit = command[3]
            timer = unit.endswith(".timer")
            active = "active" if timer else "failed" if fault == "failed" else "inactive"
            result = "exit-code" if not timer and fault == "result" else "success"
            raw = (f"LoadState=loaded\nNeedDaemonReload=no\nDropInPaths=\nFragmentPath={root / unit}\n"
                   f"UnitFileState=enabled\nActiveState={active}\nResult={result}\nExecMainStatus=0\n")
            return subprocess.CompletedProcess(command, 0, stdout=raw.encode())

        with simulation(prepared=False) as (first, second, _), patch.object(recovery, "_systemd", systemd):
            for fault in ("failed", "result", "missing", None):
                with self.subTest(fault=fault), patch.object(recovery, "subprocess") as runner:
                    runner.run.side_effect = status
                    if fault:
                        with self.assertRaises((ValueError, subprocess.CalledProcessError)):
                            recovery.arm(first.resource, second.resource, 700)
                        self.assertFalse(list(recovery._JOURNAL.iterdir()))
                    else:
                        recovery.arm(first.resource, second.resource, 700)
                        self.assertEqual(state()["phase"], "open")
            self.assertFalse(first.host.live)

    def test_interrupt_either_side_of_each_allocation_and_lose_owner(self):
        for kind in (*recovery._SHARED, *recovery._LOCAL):
            for created in (False, True):
                with self.subTest(kind=kind, created=created), simulation(prepared=False) as (first, second, _):
                    host = first.host
                    recovery.arm(first.resource, second.resource, 700)
                    with self.assertRaises(KeyboardInterrupt):
                        with recovery.allocation(first.resource, kind) as label:
                            self.assertTrue(label["resource"] == asdict(first.resource))
                            journal = (recovery._JOURNAL / "journal").read_bytes()
                            self.assertIn(label["allocation"].encode(), journal)
                            self.assertIn(b'"pending":true', journal)
                            if created:
                                host.create(label)
                            raise KeyboardInterrupt
                    del host.processes[700]
                    self.assertEqual(recovery.service(), 0)
                    self.assert_closed(first, second)
                    self.assertEqual(host.commands, [kind] if created else [])
                    self.assertEqual(recovery.service(), 0)
                    self.assertTrue(recovery.remove_all(first.resource))
                    self.assertEqual(host.commands, [kind] if created else [])

    def test_interrupt_second_allocations_with_old_scope_and_server_retained(self):
        for kind in recovery._LOCAL:
            for created in (False, True):
                with self.subTest(kind=kind, created=created), simulation() as (first, second, switch):
                    self.assertTrue(enrollment.enroll(RUN, 1))
                    switch(prepared=False)
                    with self.assertRaises(KeyboardInterrupt):
                        with recovery.allocation(second.resource, kind) as label:
                            if created:
                                first.host.create(label)
                            raise KeyboardInterrupt
                    self.assertEqual(recovery.service(), 0)
                    self.assert_closed(first, second)
                    self.assertEqual(first.host.commands.count("server"), 1)

    def test_unconfirmed_secret_removal_and_linked_handoff_prevent_closure(self):
        with simulation() as (first, _, _):
            self.assertTrue(enrollment.enroll(RUN, 1))
            source = first.boot / "handoff-1.json"
            os.link(source, first.sample.base / "other")
            self.assertIsNone(first.read(False))
            self.assertFalse(recovery.remove_all(first.resource))
            self.assertTrue(source.exists())
            self.assertFalse(recovery.observe_all(first.resource).CredentialsRemoved)
            self.assertEqual(state()["phase"], "quarantine")

    def test_failed_bind_and_interrupted_enrollment_trigger_the_timer_with_live_owner(self):
        for partial in (True, False):
            with self.subTest(partial=partial), simulation() as (first, _, _):
                if partial:
                    first.after["POST", "/partialImport"] = lost
                    self.assertIsNone(enrollment.enroll(RUN, 1))
                else:
                    self.assertTrue(enrollment.enroll(RUN, 1))
                    self.assertTrue(enrollment.remove(first.resource))
                self.assertEqual(recovery.service(), 0)
                self.assert_closed(first)
                self.assertFalse(any(first.boot.iterdir()))

    def test_unconfirmed_bootstrap_expires_with_a_live_owner_but_server_read_confirms(self):
        for step in ("before-selection", "secret", "late", "confirmed"):
            with self.subTest(step=step), simulation() as (first, _, _):
                self.assertTrue(enrollment.enroll(RUN, 1))
                if step != "before-selection":
                    enrollment.selection(RUN)
                    enrollment.confidential_bootstrap(first.resource)
                if step == "confirmed":
                    self.assertTrue(first.read(False))
                first.now += 30
                if step == "late":
                    self.assertIsNone(first.read(False))
                self.assertEqual(recovery.service(), 0)
                if step == "confirmed":
                    self.assertEqual(state()["phase"], "open")
                    self.assertTrue(first.read(False))
                else:
                    self.assert_closed(first)
                    self.assertNotIn(USER, first.records)

    def test_partial_enrollment_and_lost_replies_do_not_require_live_approvals(self):
        for effect in (("PUT", "/users/profile"), ("POST", "/partialImport"), ("PUT", USER + "/reset-password")):
            with self.subTest(effect=effect[0]), simulation() as (first, _, _):
                first.after[effect] = lost
                self.assertIsNone(enrollment.enroll(RUN, 1))
                first.sample.advance("WITHDRAWN")
                self.assertEqual(recovery.service(), 0)
                self.assert_closed(first)
                self.assertNotIn(USER, first.records)
                self.assertEqual(first.host.commands[0], "writer")

    def test_failed_bind_cancellation_expiry_owner_reuse_and_reboot(self):
        for trigger in ("bind", "cancellation", "expiry", "reused", "reboot", "server"):
            with self.subTest(trigger=trigger), simulation() as (first, _, _):
                host = first.host
                self.assertTrue(enrollment.enroll(RUN, 1))
                first.login()
                self.assertEqual(recovery.service(), 0)
                self.assertFalse(host.commands)
                if trigger == "expiry":
                    first.now += 4000
                elif trigger == "reused":
                    host.processes[700] = host.process(700) | {"start": 9000}
                elif trigger == "reboot":
                    host.boot = uid(999)
                    host.processes.clear()
                    for path in first.boot.iterdir():
                        path.unlink()
                    first.boot.rmdir()
                    for item in host.live.values():
                        if item["label"]["kind"] in recovery._PROCESSES:
                            item["state"] = "removed"
                elif trigger == "server":
                    item = host.captured[1, "server"]
                    del host.processes[item["identity"]["pid"]]
                    item["state"] = "removed"
                elif trigger == "bind":
                    self.assertTrue(recovery.remove_all(first.resource))
                else:
                    first.sample.advance("WITHDRAWN")
                self.assertEqual(recovery.service(), 0)
                self.assert_closed(first)
                self.assertIsNone(first.read())
                self.assertIsNone(enrollment.enroll(RUN, 2))

    def test_writer_quiescence_is_a_hard_precondition_and_retries_are_bounded(self):
        with simulation() as (first, _, _):
            self.assertTrue(enrollment.enroll(RUN, 1))
            first.host.before["writer"] = lost
            self.assertFalse(recovery.remove_all(first.resource))
            for _ in range(5):
                self.assertEqual(recovery.service(), 1)
            self.assertEqual(first.host.commands, ["writer"] * recovery._MAX_ATTEMPTS)
            self.assertEqual(state()["phase"], "quarantine")
            self.assertIn(USER, first.records)
            self.assertIsNone(first.read(False))
            self.assertIsNone(enrollment.enroll(RUN, 2))

    def test_expired_admin_and_lost_boot_files_require_only_cleanup_and_observation(self):
        with simulation() as (first, second, _):
            self.assertTrue(enrollment.enroll(RUN, 1))
            first.login()
            first.now += 4000
            for path in first.boot.iterdir():
                path.unlink()
            first.boot.rmdir()
            with patch.object(enrollment, "_admin", side_effect=AssertionError) as admin:
                self.assertEqual(recovery.service(), 0)
                self.assert_closed(first, second)
                self.assertTrue(enrollment.observe(first.resource).SessionsRevoked)
                admin.assert_not_called()
            self.assertEqual(first.host.revocations, [(1, "revoke"), (1, "inspect-enrollment")])
            self.assertNotIn(USER, first.records)
            self.assertEqual(first.records[USER + "/sessions"], [])

    def test_original_enrollment_and_create_proof_required_before_cleanup(self):
        for change in ("conflict", "lost-conflict", "creator", "key", "intent", "observer"):
            with self.subTest(change=change), simulation() as (first, _, _):
                if change in ("conflict", "lost-conflict"):
                    first.failures["POST", "/partialImport"] = ({"error": "collision"}, 409)
                    if change == "lost-conflict":
                        first.after["POST", "/partialImport"] = lost
                    self.assertIsNone(enrollment.enroll(RUN, 1))
                    first.records[USER] = {"id": first.handoff["subject"], "username": first.username}
                    first.records[first.search] = [first.records[USER]]
                else:
                    self.assertTrue(enrollment.enroll(RUN, 1))
                if change == "creator":
                    first.records[CREATE][0]["authDetails"]["userId"] = uid(997)
                if change == "key":
                    first.records["/keys"]["keys"][0]["publicKey"] = "foreign"
                if change == "intent":
                    with recovery.locked() as journal:
                        journal.data["starts"][0]["enrollment"]["intent"] = "a" * 64
                        journal.sync()

                def call(binding, action, label, identity=None):
                    result = first.host.call(binding, action, label, identity)
                    if change == "observer" and action == "inspect-enrollment":
                        result["identity"] = identity | {"realm": uid(998)}
                    return result

                with patch.object(recovery, "_call", call):
                    self.assertFalse(recovery.remove_all(first.resource))
                self.assertEqual(state()["phase"], "quarantine")
                self.assertNotIn("realm", first.host.commands)
                if change != "observer":
                    self.assertIn(USER, first.records)
                    self.assertNotIn(("POST", USER + "/logout"), first.mutations)
                self.assertFalse((enrollment._STATE / "1.retired").exists())

    def test_individual_secret_removal_interruptions_resume_from_durable_proofs(self):
        for kind in recovery._SECRETS:
            with self.subTest(kind=kind), simulation() as (first, _, _):
                self.assertTrue(enrollment.enroll(RUN, 1))
                def interrupt():
                    raise KeyboardInterrupt
                first.host.after[kind] = interrupt
                with self.assertRaises(KeyboardInterrupt):
                    recovery.remove_all(first.resource)
                self.assertFalse((first.boot / recovery._secret_names(0)[kind]).exists())
                self.assertEqual(state()["attempts"][-1]["outcome"], "interrupted")
                self.assertEqual(recovery.service(), 0)
                self.assert_closed(first)
                for secret in recovery._SECRETS:
                    self.assertEqual(first.host.commands.count(secret), 1)

    def test_cancellation_persists_while_journal_is_contended(self):
        with simulation() as (first, _, _), ThreadPoolExecutor(max_workers=1) as pool:
            self.assertTrue(enrollment.enroll(RUN, 1))
            with recovery.locked() as journal:
                self.assertFalse(pool.submit(recovery.remove_all, first.resource).result(timeout=2))
                self.assertTrue((recovery._JOURNAL / "cancelled").exists())
                with self.assertRaises(ValueError):
                    journal.verify(1)
            self.assertIsNone(first.read(False))
            self.assertEqual(recovery.service(), 0)
            self.assert_closed(first)

    def test_recovery_peer_observes_unconfirmed_triple_and_cancels_under_contention(self):
        with simulation() as (first, _, _):
            self.assertTrue(enrollment.enroll(RUN, 1))
            path = first.sample.base
            pins = _certificates(path)
            pins["recovery"] = peers._spki(x509.load_pem_x509_certificate((path / "unknown").read_bytes()))
            operator = peers.Operator(RUN, ENDPOINT, path / "ca", path / "operator", path / "operator.key", pins)

            def send(operation, resource=first.resource):
                return _exchange(operator, path, "unknown", _frame(_request(operation, resource)))

            with recovery.locked():
                self.assertEqual(recovery.service(), 0)
                self.assertEqual(send("observe-all", replace(first.resource, RealmInstance=uid(998))), peers._DENIED)
                reply = send("observe-all")
                self.assertTrue(reply.startswith(b"HTTP/1.1 200 OK"))
                report = recovery._parse(reply.split(b"\r\n\r\n")[1])["Result"]
                self.assertEqual(report, asdict(enrollment.WorksRegistryRemoval(first.resource)))
                self.assertEqual(send("remove-all"), peers._DENIED)
                self.assertTrue((recovery._JOURNAL / "cancelled").exists())
            self.assertEqual(recovery.service(), 0)
            self.assert_closed(first)
            with recovery.locked():
                reply = send("observe-all")
                self.assertEqual(recovery._parse(reply.split(b"\r\n\r\n")[1])["Result"], report)

    def test_stalled_allocations_are_fenced_before_cleanup_and_late_callbacks_fail(self):
        for created in (False, True):
            for trigger in ("cancel", "expiry", "owner"):
                with self.subTest(created=created, trigger=trigger), simulation(prepared=False) as (first, second, _):
                    recovery.arm(first.resource, second.resource, 700)
                    host = first.host
                    with ThreadPoolExecutor(max_workers=1) as pool, self.assertRaises(ValueError):
                        with recovery.allocation(first.resource, "writer") as label:
                            if created:
                                host.create(label)
                            self.assertEqual(pool.submit(recovery.service).result(timeout=3), 0)
                            self.assertEqual(state()["phase"], "open")
                            if trigger == "cancel":
                                self.assertTrue(pool.submit(recovery.remove_all, first.resource).result(timeout=3))
                            else:
                                if trigger == "owner":
                                    host.processes.pop(700)
                                else:
                                    first.now += 31
                                self.assertEqual(pool.submit(recovery.service).result(timeout=3), 0)
                            self.assert_closed(first, second)
                            self.assertIn(label["allocation"], host.fences)
                            with self.assertRaises(ValueError):
                                host.create(label)
                    self.assertEqual(host.commands, ["writer"] if created else [])
                    self.assert_closed(first)

    def test_missing_drain_blocks_teardown_and_late_creation_before_retry(self):
        with simulation(prepared=False) as (first, second, _):
            recovery.arm(first.resource, second.resource, 700)
            host = first.host
            host.allocate(first.resource, "dns")
            with self.assertRaises(ValueError):
                with recovery.allocation(first.resource, "writer") as label:
                    host.before["fence"] = lost
                    self.assertFalse(recovery.remove_all(first.resource))
                    self.assertEqual(host.commands, [])
                    self.assertEqual(state()["phase"], "quarantine")
                    with self.assertRaises(ValueError):
                        host.create(label)
            host.before.clear()
            self.assertEqual(recovery.service(), 0)
            self.assert_closed(first, second)

    def test_forward_effect_and_positive_read_recheck_after_last_provider(self):
        for step in ("profile", "subject", "password", "credential", "read", "expiry", "owner"):
            with self.subTest(step=step), simulation() as (first, _, _):
                original = recovery._Journal.mutation
                checks = 0

                def call(binding, action, label, identity=None):
                    nonlocal checks
                    result = first.host.call(binding, action, label, identity)
                    if action == "inspect" and label["kind"] == "writer":
                        checks += 1
                        if checks == (2 if step in ("read", "expiry", "owner") else 1):
                            if step == "expiry":
                                first.now += 4000
                            elif step == "owner":
                                first.host.processes.pop(700)
                            else:
                                first.sample.advance("WITHDRAWN")
                    return result

                def mutate(journal, entry, name, identity):
                    if name != step:
                        return original(journal, entry, name, identity)
                    with patch.object(recovery, "_call", call):
                        return original(journal, entry, name, identity)

                if step in ("read", "expiry", "owner"):
                    self.assertTrue(enrollment.enroll(RUN, 1))
                    with patch.object(recovery, "_call", call):
                        self.assertIsNone(first.read(False))
                    self.assertEqual(checks, 2)
                else:
                    with patch.object(recovery._Journal, "mutation", mutate):
                        self.assertIsNone(enrollment.enroll(RUN, 1))
                    self.assertEqual(len(first.mutations), ("profile", "subject", "password", "credential").index(step))
                    self.assertFalse((enrollment._STATE / "1.active").exists())
                self.assertEqual(state()["phase"], "quarantine")
                self.assertEqual(recovery.service(), 0)
                self.assert_closed(first)

    def test_transient_ownership_mismatch_stays_quarantined_after_restoration(self):
        with simulation() as (first, _, _):
            self.assertTrue(enrollment.enroll(RUN, 1))
            container = first.host.captured[1, "container"]
            with patch.dict(container["label"], {"owner": uid(909)}):
                self.assertIsNone(first.read(False))
            self.assertEqual(state()["phase"], "quarantine")
            self.assertIsNone(first.read(False))
            self.assertEqual(recovery.service(), 0)
            self.assert_closed(first)

    def test_reused_pid_foreign_label_wrong_container_id_and_mismatched_realm(self):
        for change in ("pid", "label", "id", "realm"):
            with self.subTest(change=change), simulation() as (first, _, _):
                self.assertTrue(enrollment.enroll(RUN, 1))
                host = first.host
                if change == "pid":
                    pid = host.captured[1, "writer"]["identity"]["pid"]
                    host.processes[pid] = host.process(pid) | {"start": 9999}
                elif change == "label":
                    host.captured[1, "container"]["label"]["owner"] = uid(997)
                elif change == "id":
                    host.captured[1, "container"]["identity"] = "b" * 64
                else:
                    first.records[""]["id"] = uid(998)
                self.assertFalse(recovery.remove_all(first.resource))
                if change == "pid":
                    self.assertFalse(host.commands)
                if change == "realm":
                    self.assertIn(USER, first.records)
                self.assertNotIn("container", host.commands)
                self.assertEqual(state()["phase"], "quarantine")
                self.assertIsNone(first.read(False))

    def test_original_receipt_and_offline_scope_survive_recreation_until_closure(self):
        with simulation() as (first, second, switch):
            host = first.host
            self.assertTrue(enrollment.enroll(RUN, 1))
            first.login()
            path = publish(first)
            original = path.stat().st_ino
            with self.assertRaises(ValueError):
                host.allocate(second.resource, "writer")
            switch()
            self.assertIn("writer", host.commands)
            self.assertNotIn("server", host.commands)
            self.assertEqual(host.captured[1, "scope"]["state"], "inactive")
            self.assertEqual(path.stat().st_ino, original)
            self.assertTrue(enrollment.enroll(RUN, 2))
            second.login()
            before = len(second.requests)
            self.assertTrue(enrollment.observe(first.resource).SessionsRevoked)
            self.assertTrue(enrollment.remove(first.resource))
            self.assertEqual(len(second.requests), before)
            self.assertTrue(second.read())
            self.assertNotEqual(publish(second).stat().st_ino, original)
            self.assertTrue(recovery.remove_all(second.resource))
            self.assert_closed(first, second)
            self.assertFalse(path.exists())
            self.assertEqual(host.captured[1, "scope"]["state"], "removed")
            self.assertEqual(host.commands.count("server"), 1)

    def test_transition_requires_session_and_grant_proof_before_realm_removal(self):
        with simulation() as (first, _, switch):
            self.assertTrue(enrollment.enroll(RUN, 1))
            first.records[first.ui + "/user-sessions?first=0&max=1"] = [{}]
            with self.assertRaises(ValueError):
                switch()
            self.assertNotIn("realm", first.host.commands)
            self.assertTrue(enrollment.observe(first.resource).GrantsRemoved)
            self.assertFalse(enrollment.observe(first.resource).SessionsRevoked)
            self.assertEqual(state()["phase"], "quarantine")

    def test_stage_interruptions_and_unacknowledged_publication(self):
        for phase in ("intent", "open", "anonymous", "created", "rename", "publish"):
            with self.subTest(phase=phase), simulation() as (first, _, _):
                self.assertTrue(enrollment.enroll(RUN, 1))
                path = publish(first, phase)
                first.now += 31
                if phase == "publish":
                    del first.host.processes[700]
                self.assertEqual(recovery.service(), 0)
                self.assertFalse(path.exists())
                self.assert_closed(first)

    def test_moved_linked_replaced_and_unobserved_files_never_prove_absence(self):
        for change in ("moved", "linked", "replaced", "observer"):
            with self.subTest(change=change), simulation() as (first, _, _):
                self.assertTrue(enrollment.enroll(RUN, 1))
                path = publish(first)
                foreign = first.sample.base / "other"
                if change == "linked":
                    os.link(path, foreign)
                else:
                    path.rename(foreign)
                if change == "replaced":
                    write(path, b"foreign")
                if change == "observer":
                    first.host.close()
                    first.host.descriptors.clear()
                self.assertFalse(recovery.remove_all(first.resource))
                self.assertTrue(foreign.exists())
                if change in ("linked", "replaced"):
                    self.assertTrue(path.exists())
                self.assertFalse(recovery.observe_all(first.resource).FilesRemoved)
                self.assertEqual(state()["phase"], "quarantine")

    def test_handoff_requires_original_parent_name_and_single_link_before_and_after_transition(self):
        for change in ("parent", "name", "link", "substitution"):
            for after in (False, True):
                with self.subTest(change=change, after=after), simulation() as (first, second, switch):
                    self.assertTrue(enrollment.enroll(RUN, 1))
                    path = publish(first)
                    if after:
                        switch()
                    other = first.sample.base / "other"
                    if change == "parent":
                        path.parent.rename(other)
                        path.parent.mkdir(mode=0o700)
                    elif change == "link":
                        os.link(path, other)
                    else:
                        path.rename(other)
                        if change == "substitution":
                            write(path, b"foreign")
                    if after:
                        self.assertIsNone(enrollment.enroll(RUN, 2))
                        self.assertFalse(second.requests)
                    else:
                        with self.assertRaises(ValueError):
                            switch()
                        self.assertNotIn("realm", first.host.commands)
                    self.assertEqual(state()["phase"], "quarantine")
                    self.assertFalse(recovery.remove_all(first.resource))
                    self.assertTrue(other.exists())

    def test_pending_rename_and_per_start_retirement_survive_rotation(self):
        with simulation() as (first, second, switch):
            self.assertTrue(enrollment.enroll(RUN, 1))
            publish(first)
            publish(first)
            switch()
            self.assertTrue(enrollment.enroll(RUN, 2))
            target = publish(second, "rename")
            self.assertIsNotNone(second.read(False))
            files = state()["files"]
            recovery.track(second.resource, "publish", metadata(files[-1]["id"], target))
            publish(second)
            files = state()["files"]
            self.assertEqual([f["index"] for f in files], [0, 0, 1, 1])
            self.assertEqual([f["retired"] for f in files], [True, True, True, False])
            # Losing just one original inode witness prevents both reports.
            with patch.dict(first.host.descriptors):
                del first.host.descriptors[files[0]["id"]]
                self.assertFalse(recovery.remove_all(second.resource))
                self.assertFalse(recovery.observe_all(first.resource).FilesRemoved)
                self.assertFalse(recovery.observe_all(second.resource).FilesRemoved)
            self.assertTrue(recovery.remove_all(second.resource))
            self.assert_closed(first, second)

    def test_timer_rechecks_only_registered_pending_link_and_rename(self):
        for change in ("link", "rename", "empty", "foreign"):
            with self.subTest(change=change), simulation() as (first, _, _):
                refused = change in ("empty", "foreign")
                self.assertTrue(enrollment.enroll(RUN, 1))
                self.assertTrue(first.read(False))
                target = publish(first)
                host = first.host
                nonce = str(uuid4())
                staging = host.custody / ("access." + nonce.replace("-", ""))
                recovery.track(first.resource, "stage", metadata(nonce, host.custody))
                fd = os.open(host.custody, os.O_TMPFILE | os.O_RDWR, 0o600)
                directory = os.open(host.custody, os.O_DIRECTORY)
                try:
                    descriptor = Path(f"/proc/self/fd/{fd}")
                    recovery.track(first.resource, "created", metadata(nonce, descriptor))
                    if change != "link":
                        os.link(descriptor, staging.name, dst_dir_fd=directory, follow_symlinks=True)
                    changed = False

                    def inspect(binding, action, label, identity=None):
                        nonlocal changed
                        proof = host.call(binding, action, label, identity)
                        if action == "inspect" and label["allocation"] == nonce and not changed:
                            changed = True
                            if change == "link":
                                os.link(descriptor, staging.name, dst_dir_fd=directory, follow_symlinks=True)
                            elif change in ("rename", "empty"):
                                if change == "rename":
                                    os.write(fd, b"inert")
                                staging.replace(target)
                            else:
                                write(host.custody / "foreign", b"unowned")
                        return proof

                    with patch.object(recovery, "_call", inspect):
                        self.assertEqual(recovery.service(), 1 if refused else 0)
                    self.assertTrue(changed)
                    self.assertEqual(state()["phase"], "quarantine" if refused else "open")
                finally:
                    os.close(directory)
                    os.close(fd)

    def test_unacknowledged_name_does_not_authorize_unlink(self):
        with simulation() as (first, _, _):
            self.assertTrue(enrollment.enroll(RUN, 1))
            staging = publish(first, "open")
            write(staging, b"foreign")
            self.assertFalse(recovery.remove_all(first.resource))
            self.assertEqual(staging.read_bytes(), b"foreign")
            self.assertEqual(state()["phase"], "quarantine")

    def test_transient_preallocation_entry_and_staging_identity_failures_block_reuse(self):
        with simulation(prepared=False) as (first, second, _):
            recovery.arm(first.resource, second.resource, 700)
            def foreign(binding, action, label, identity=None):
                result = first.host.call(binding, action, label, identity)
                return result | {"label": {}} if action == "inspect" else result
            with patch.object(recovery, "_call", foreign), self.assertRaises(ValueError):
                first.host.allocate(first.resource, "writer")
            self.assertEqual(state()["phase"], "quarantine")
            with self.assertRaises(ValueError):
                first.host.allocate(first.resource, "writer")
            self.assertFalse(first.host.live)
        with simulation() as (first, _, _):
            with patch.dict(first.handoff, {"clientId": uid(997)}):
                first.publish()
                self.assertIsNone(enrollment.enroll(RUN, 1))
            first.publish()
            self.assertEqual(state()["phase"], "quarantine")
            self.assertIsNone(enrollment.enroll(RUN, 1))
        with simulation() as (first, _, _):
            self.assertTrue(enrollment.enroll(RUN, 1))
            with self.assertRaises(ValueError):
                recovery.track(first.resource, "stage", f"{uuid4()}:1:1")
            self.assertEqual(state()["phase"], "quarantine")
            self.assertIsNone(first.read(False))

    def test_serialized_retries_after_lost_remove_and_lost_observer(self):
        with simulation() as (first, _, _):
            self.assertTrue(enrollment.enroll(RUN, 1))
            first.after["DELETE", USER] = lost
            first.host.after["realm"] = lost
            with ThreadPoolExecutor(max_workers=1) as pool:
                def concurrent():
                    self.assertEqual(pool.submit(recovery.service).result(timeout=2), 0)
                first.host.before["writer"] = concurrent
                with patch.object(recovery, "_verified", side_effect=lost):
                    self.assertFalse(recovery.remove_all(first.resource))
            self.assertEqual(state()["phase"], "quarantine")
            self.assertFalse(recovery.observe_all(first.resource).RealmRemoved)
            commands = list(first.host.commands)
            self.assertTrue(recovery.remove_all(first.resource))
            self.assertTrue(recovery.remove_all(first.resource))
            self.assertEqual(first.host.commands, commands)
            self.assertEqual(first.mutations.count(("DELETE", USER)), 1)
            self.assertGreaterEqual(state()["failures"], 3)
            self.assert_closed(first)

    def test_each_of_nine_flags_is_required_on_either_start(self):
        with simulation() as (first, second, switch):
            self.assertTrue(enrollment.enroll(RUN, 1))
            switch()
            self.assertTrue(enrollment.enroll(RUN, 2))
            self.assertTrue(recovery.remove_all(second.resource))
            reports = [recovery.observe_all(realm.resource) for realm in (first, second)]
            for index in (0, 1):
                for flag in set(asdict(reports[index])) - {"Resource"}:
                    incomplete = reports.copy()
                    incomplete[index] = replace(reports[index], **{flag: False})
                    with self.subTest(index=index, flag=flag), patch.object(
                            recovery, "_observe", side_effect=incomplete), self.assertRaises(ValueError):
                        recovery.observe_all(first.resource)

    def test_server_and_gateway_cannot_use_operator_teardown_or_foreign_stage(self):
        with simulation() as (first, _, _):
            self.assertTrue(enrollment.enroll(RUN, 1))
            path = first.sample.base
            pins = _certificates(path)
            operator = peers.Operator(RUN, ENDPOINT, path / "ca", path / "operator", path / "operator.key", pins)
            for role in ("server", "gateway"):
                for op in ("remove-all", "observe-all", "stage", "created", "publish"):
                    value = str(uuid4()) + ":1:1" if op in ("stage", "created", "publish") else None
                    request = _request(op, first.resource, value)
                    self.assertTrue(_exchange(operator, path, role, _frame(request)) == peers._DENIED)
            self.assertFalse(first.host.commands)
            self.assertFalse(state()["files"])

    def test_foreign_or_torn_journal_blocks_forward_access_and_recovery(self):
        with simulation() as (first, _, _):
            self.assertTrue(enrollment.enroll(RUN, 1))
            path = recovery._JOURNAL / "journal"
            data = path.read_bytes()
            for value in (first.token, first.password, first.handoff["secret"], str(first.host.custody)):
                self.assertTrue(value.encode() not in data)
            write(path, b"{")
            self.assertIsNone(first.read(False))
            self.assertEqual(recovery.service(), 1)
            self.assertFalse(first.host.commands)

    def test_unit_templates_have_boot_periodic_and_finite_execution(self):
        root = Path(recovery.__file__).parent / "systemd"
        timer = (root / "works-registry-recovery.timer").read_text()
        service = (root / "works-registry-recovery.service").read_text()
        self.assertIn("OnBootSec=", timer)
        self.assertIn("OnUnitInactiveSec=", timer)
        self.assertIn("ConditionDirectoryNotEmpty=/var/lib/hexalith/works-registry-recovery", service.splitlines())
        self.assertIn("TimeoutStartSec=35s", service)
        self.assertIn("recovery.service()", service)
