#!/usr/bin/env python3
"""Story 2.10 local lifecycle scenarios on Parties with the pinned released hexalith-module.

Stdlib only. Drives Parties' committed lifecycle fixtures through their control.json files, acts only
on run ids this driver issued, and runs `down` for every issued owner on every exit path.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

MANIFEST = 'module/hexalith.module-manifest.v2.json'
OWNER, ATTACHED = 'lifecycle-package', 'attached-lifecycle-package'
PROFILES = (OWNER, ATTACHED)
SCENARIOS = ('success', 'failure', 'startup-timeout', 'cancellation', 'collision', 'owner-finish-hold',
             'owner-cancel-attached', 'attached-failure-expiry', 'failure-then-cancellation')
CI_RUNS = tuple('https://github.com/Hexalith/Hexalith.Parties/actions/runs/' + run
                for run in ('42521615234', '42526256372', '42528046681'))
DATA = Path.home() / '.local/share/hexalith-builds'  # 6.3.0 scrubs XDG_DATA_HOME from children: never relocate.
STATE, CONTROLS = DATA / 'g4-runs', DATA / 'ci-qualification'
DIAGNOSTICS = STATE / 'diagnostics'
SHORT_HOLD = 45
_SIGNALS = {signal.SIGINT, signal.SIGTERM, signal.SIGHUP}


def _unblock_signals():
    signal.pthread_sigmask(signal.SIG_UNBLOCK, _SIGNALS)


class Failure(Exception):
    """A scenario step that could not be observed; the message never carries a path or tool text."""


class Refused(Failure):
    """A nonzero suite exit before readiness stops the campaign."""


class InventoryFailure(Failure):
    """Docker or the runner could not supply a verifiable inventory."""


# ---- Pure projections and verdicts (unit-tested) ----

def now():
    return datetime.now(timezone.utc).isoformat()


def manifest_suites(doc, profiles=PROFILES):
    """Resolve the declared suite entry paths for the requested test profiles from a v2 manifest."""
    if not isinstance(doc, dict):
        raise ValueError('Manifest JSON is missing or invalid.')
    modules = doc.get('modules')
    if not isinstance(modules, list):
        raise ValueError('Manifest JSON has invalid modules list.')
    entries = {}
    for module in modules:
        if not isinstance(module, dict):
            continue
        tests = module.get('tests')
        if tests is None:
            continue
        if not isinstance(tests, list):
            raise ValueError('Manifest JSON has invalid tests list.')
        for test in tests:
            if not isinstance(test, dict):
                continue
            name = test.get('name')
            if name not in profiles:
                continue
            entry = test.get('entry')
            if not isinstance(entry, str) or not entry.strip():
                raise ValueError(f'Manifest test profile {name} has no entry path.')
            candidate = Path(entry)
            if candidate.is_absolute() or '..' in candidate.parts:
                raise ValueError(f'Manifest test profile {name} has an invalid relative entry path.')
            if name in entries:
                raise ValueError(f'Manifest declares duplicate test profile {name}.')
            entries[name] = entry
    missing = [name for name in profiles if name not in entries]
    if missing:
        raise ValueError('Manifest is missing test profiles: ' + ', '.join(missing) + '.')
    return tuple(entries[name] for name in profiles)


def read_json(path):
    try:
        return json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None  # Missing, or a producer's partial write; the caller polls again.


def last_json(text):
    for line in reversed((text or '').splitlines()):
        try:
            value = json.loads(line)
        except ValueError:
            continue
        if isinstance(value, dict):
            return value
    return {}


def _nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def _run_id(value):
    return isinstance(value, str) and re.fullmatch('[0-9a-f]{32}', value) is not None


def _diagnostics(output):
    items = output.get('diagnostics') if isinstance(output, dict) else None
    return (item for item in items if isinstance(item, dict)) if isinstance(items, list) else ()


def rule_ids(output):
    outcome = output.get('outcome') if isinstance(output, dict) else None
    entries = [*_diagnostics(output), outcome] if isinstance(outcome, dict) else _diagnostics(output)
    return sorted({rule for item in entries if _nonempty(rule := item.get('ruleId'))})


def reasons(output):
    return sorted({field for item in _diagnostics(output) if _nonempty(field := item.get('field'))})


def extract(doc):
    """Project the bounded public fields of one hexalith.test-result.v1 document."""
    if not isinstance(doc, dict):
        return None
    bindings = doc.get('bindings') or {}
    run, tool = bindings.get('run') or {}, bindings.get('tool') or {}
    startup = (bindings.get('deadlines') or {}).get('startup') or {}
    terminal, cleanup, retention = doc.get('terminal') or {}, doc.get('cleanup') or {}, doc.get('retention') or {}
    return {'runId': run.get('runId'), 'role': run.get('role'), 'ownerRunId': run.get('ownerRunId'),
            'environmentId': run.get('environmentId'), 'attemptId': run.get('attemptId'),
            'toolVersion': tool.get('version'), 'toolContentIdentity': tool.get('contentIdentity'),
            'outcome': terminal.get('outcome'), 'cause': terminal.get('cause'), 'recordedAt': terminal.get('recordedAt'),
            'diagnosticIds': terminal.get('diagnosticIds') or [],
            'startup': {'effectiveSeconds': startup.get('effectiveSeconds'),
                        'actualDurationSeconds': startup.get('actualDurationSeconds'),
                        'override': (startup.get('override') or {}).get('state')},
            'retention': retention.get('disposition'), 'cleanup': cleanup.get('disposition'),
            'cleanupObservedAt': cleanup.get('observedAt'), 'leftovers': cleanup.get('leftoverResourceIds') or []}


def hold_view(item):
    if not isinstance(item, dict):
        return None
    keys = ('attachedRunId', 'originalAttachmentRequestId', 'requestedHoldSeconds', 'effectiveHoldSeconds',
            'acceptedAtUtc', 'expiresAtUtc', 'endedAtUtc', 'endReason', 'outcome')
    return {**{key: item.get(key) for key in keys}, 'kind': 'hold-only' if item.get('execution') is None else 'attached-suite'}


def _unready_names(items):
    if not isinstance(items, list):
        return []
    names = []
    for item in items:
        if isinstance(item, dict) and isinstance(item.get('name'), str) and item['name'].strip() and item.get('state') != 'Healthy':
            names.append(item['name'])
        elif isinstance(item, str) and item.strip():
            names.append(item)
    return names


def startup_failure_facts(failure, report=None):
    """Extract bounded startup-timeout unready-resource facts from startup-failure.json or summary.json."""
    if isinstance(failure, dict) and failure.get('ruleId') == 'HXR021':
        unready = _unready_names(failure.get('unreadyResources'))
        if unready:
            return {'startupFailureRecorded': True, 'failingResource': failure.get('resource'), 'unreadyResources': unready}
    if (isinstance(report, dict) and report.get('schema') == 'hexalith.g4-startup-report.v1'
            and report.get('ruleId') == 'HXR021'):
        unready = _unready_names(report.get('resources'))
        if unready:
            return {'startupFailureRecorded': True, 'failingResource': unready[0], 'unreadyResources': unready}
    return {'startupFailureRecorded': False, 'failingResource': None, 'unreadyResources': None}


def utc(value):
    return datetime.fromisoformat(str(value).replace('Z', '+00:00'))


def _run(row, role):
    return next((run for run in row.get('runs', []) if run.get('role') == role), {})


def _is(role, key, *values):
    return lambda row: any(_matches(_run(row, role).get(key), value) for value in values)


def _matches(actual, expected):
    return isinstance(actual, bool) == isinstance(expected, bool) and actual == expected


def _number(value):
    return type(value) is int or (type(value) is float and math.isfinite(value))


def _version(value):
    return value.casefold() if isinstance(value, str) else None


def _fact(key, value=True):
    return lambda row: _matches(row.get('facts', {}).get(key), value)


def _clean(role):
    def check(row):
        run = _run(row, role)
        return (('downExitCode' not in run or _matches(run['downExitCode'], 0))
                and run.get('cleanup') == 'complete' and run.get('leftovers') == []
                and _matches(run.get('containersAfter'), 0) and run.get('listedAfter') is False)
    return check


def _clean_at_exit(role):
    def check(row):
        run = _run(row, role)
        return (_matches(run.get('containersAtExit'), 0)
                and all(key not in run or _matches(run[key], expected) for key, expected in (
                    ('listedAtExit', False), ('cleanupAtExit', 'complete'), ('leftoversAtExit', []))))
    return check


def _collision_peer_clean_at_exit(row):
    peer = _run(row, 'peer')
    if not peer.get('runId'):
        return True
    if peer.get('retentionAtExit') == 'failure-retained':
        return _matches(peer.get('containersAtExit'), 0)  # Refusal may retain metadata, but never a container.
    return _clean_at_exit('peer')(row)


def _startup_fields(startup, minimum=0):
    if not isinstance(startup, dict):
        return False
    actual, effective = startup.get('actualDurationSeconds'), startup.get('effectiveSeconds')
    return _matches(effective, 600) and _number(actual) and actual >= minimum


def _startup(row):
    return _startup_fields(_run(row, 'owner').get('startup'), 600)


def _refused_owner_passed(row):
    facts = row.get('facts') or {}
    refusal = set(facts.get('refusal') or ())
    code = facts.get('refusalExitCode')
    return {'HXR035', 'owner-passed'}.issubset(refusal) and facts.get('refusalAttached', False) is False and (
        'refusalExitCode' not in facts or (isinstance(code, int) and not isinstance(code, bool) and code != 0))


def _expiry_unchanged(row):
    facts = row.get('facts') or {}
    hold = facts.get('hold')
    return facts.get('expiryUnchanged') is True and (hold is None or hold.get('expiresAtUtc') is not None)


CHECKS = {
    'success': {'exit-0': _is('owner', 'exitCode', 0), 'passed': _is('owner', 'outcome', 'passed'),
                'tests-completed': _is('owner', 'cause', 'tests-completed'),
                'not-retained': _is('owner', 'retentionAtExit', 'not-retained'),
                'no-leftovers-at-exit': _clean_at_exit('owner'),
                'first-outcome-stable': _is('owner', 'firstOutcomeStable', True), 'clean': _clean('owner')},
    'failure': {'exit-4': _is('owner', 'exitCode', 4), 'failed': _is('owner', 'outcome', 'failed'),
                'test-failure': _is('owner', 'cause', 'test-failure'),
                'failure-retained': _is('owner', 'retentionAtExit', 'failure-retained'),
                'resources-retained': lambda row: (_run(row, 'owner').get('containersAtExit') or 0) > 0,
                'released-after-down': _is('owner', 'retention', 'released'),
                'first-outcome-stable': _is('owner', 'firstOutcomeStable', True),
                'clean-after-down': _clean('owner')},
    'startup-timeout': {'exit-3': _is('owner', 'exitCode', 3), 'failed': _is('owner', 'outcome', 'failed'),
                        'HXR021': lambda row: 'HXR021' in _run(row, 'owner').get('ruleIds', []),
                        'startup-timeout': _is('owner', 'cause', 'startup-timeout'),
                        'default-600-elapsed': _startup,
                        'unready-recorded': _fact('startupFailureRecorded'),
                        'partial-retained': lambda row: (_run(row, 'owner').get('retentionAtExit') == 'failure-retained'
                                                         and (_run(row, 'owner').get('containersAtExit') or 0) > 0),
                        'released-after-down': _is('owner', 'retention', 'released'),
                        'first-outcome-stable': _is('owner', 'firstOutcomeStable', True),
                        'clean-after-down': _clean('owner')},
    'cancellation': {'exit-130': _is('owner', 'exitCode', 130), 'cancelled': _is('owner', 'outcome', 'cancelled'),
                     'run-cancelled': _is('owner', 'cause', 'run-cancelled'),
                     'not-retained': _is('owner', 'retentionAtExit', 'not-retained'),
                     'no-leftovers-at-exit': _clean_at_exit('owner'),
                     'first-outcome-stable': _is('owner', 'firstOutcomeStable', True), 'clean': _clean('owner')},
    'collision': {'peer-exit-3': _is('peer', 'exitCode', 3),
                  'refused-HXR031': lambda row: 'HXR031' in _run(row, 'peer').get('ruleIds', []),
                  'names-first-run': _fact('namesFirstRun'), 'first-unaffected': _fact('firstUnaffected'),
                  'peer-not-listed': lambda row: _run(row, 'peer').get('listedAfter') in (False, None),
                  'peer-no-leftovers-at-exit': _collision_peer_clean_at_exit,
                  'peer-clean': lambda row: _clean('peer')(row) if _run(row, 'peer').get('runId') else True,
                  'first-passed': _is('owner', 'outcome', 'passed'), 'first-exit-0': _is('owner', 'exitCode', 0),
                  'first-tests-completed': _is('owner', 'cause', 'tests-completed'),
                  'not-retained': _is('owner', 'retentionAtExit', 'not-retained'),
                  'no-leftovers-at-exit': _clean_at_exit('owner'),
                  'first-outcome-stable': _is('owner', 'firstOutcomeStable', True), 'clean': _clean('owner')},
    'owner-finish-hold': {'hold-admitted': _fact('holdAdmitted'), 'passed-at-once': _fact('passedWhileHeld'),
                          'cleanup-waits': _fact('cleanupPending'), 'refused-owner-passed': _refused_owner_passed,
                          'hold-ended': _fact('holdEnded'), 'exit-0': _is('owner', 'exitCode', 0),
                          'passed': _is('owner', 'outcome', 'passed'),
                          'tests-completed': _is('owner', 'cause', 'tests-completed'),
                          'not-retained': _is('owner', 'retentionAtExit', 'not-retained'),
                          'no-leftovers-at-exit': _clean_at_exit('owner'),
                          'first-outcome-stable': _is('owner', 'firstOutcomeStable', True), 'clean': _clean('owner')},
    'owner-cancel-attached': {'attached-withdrawn': _fact('attachedEnd', ['withdrawn', 'owner-cancelled']),
                              'attached-outcome': _is('attached', 'outcome', 'withdrawn'),
                              'attached-cause': _is('attached', 'cause', 'owner-cancelled'),
                              'attached-exit-130': _is('attached', 'exitCode', 130),
                              'withdrawn-before-teardown': _fact('withdrawnBeforeTeardown'),
                              'owner-cancelled': _is('owner', 'outcome', 'cancelled'), 'owner-exit-130': _is('owner', 'exitCode', 130),
                              'owner-run-cancelled': _is('owner', 'cause', 'run-cancelled'),
                              'not-retained': _is('owner', 'retentionAtExit', 'not-retained'),
                              'no-leftovers-at-exit': _clean_at_exit('owner'),
                              'first-outcome-stable': _is('owner', 'firstOutcomeStable', True), 'clean': _clean('owner')},
    'attached-failure-expiry': {'owner-exit-0': _is('owner', 'exitCode', 0), 'owner-passed': _is('owner', 'outcome', 'passed'),
                                'owner-tests-completed': _is('owner', 'cause', 'tests-completed'),
                                'owner-failure-retained': _is('owner', 'retentionAtExit', 'failure-retained'),
                                'resources-retained': lambda row: (_run(row, 'owner').get('containersAtExit') or 0) > 0,
                                'released-after-down': _is('owner', 'retention', 'released'),
                                'first-outcome-stable': _is('owner', 'firstOutcomeStable', True),
                                'attached-exit-4': _is('attached', 'exitCode', 4),
                                'attached-failed': _is('attached', 'outcome', 'failed'),
                                'attached-test-failure': _is('attached', 'cause', 'test-failure'),
                                'environment-retained': _fact('retainedAfterAttachedFailure'),
                                'owner-untouched': _fact('ownerUntouched'),
                                'expiry-withdrawn': _fact('expiryEnd', ['withdrawn', 'expired']),
                                'expiring-exit-130': _is('expiring', 'exitCode', 130),
                                'expiring-withdrawn': _is('expiring', 'outcome', 'withdrawn'),
                                'hold-expired': _is('expiring', 'cause', 'hold-expired'),
                                'expiry-unchanged': _expiry_unchanged, 'retry-HXR036': _fact('retryRefused'),
                                'retry-expired-reason': lambda row: 'attachment-expired' in (row.get('facts', {}).get('retryReasons') or []),
                                'clean-after-down': _clean('owner')},
    'failure-then-cancellation': {'attached-exit-4': _is('attached', 'exitCode', 4),
                                  'attached-failed': _is('attached', 'outcome', 'failed'),
                                  'attached-test-failure': _is('attached', 'cause', 'test-failure'),
                                  'failure-unchanged': _fact('attachmentUnchanged'),
                                  'retention-unchanged': _fact('retentionUnchanged'),
                                  'second-end-first-outcome': _fact('secondEndFirstOutcome'),
                                  'owner-exit-130': _is('owner', 'exitCode', 130),
                                  'owner-cancelled': _is('owner', 'outcome', 'cancelled'),
                                  'owner-run-cancelled': _is('owner', 'cause', 'run-cancelled'),
                                  'owner-failure-retained': _is('owner', 'retentionAtExit', 'failure-retained'),
                                  'resources-retained': lambda row: (_run(row, 'owner').get('containersAtExit') or 0) > 0,
                                  'released-after-down': _is('owner', 'retention', 'released'),
                                  'first-outcome-stable': _is('owner', 'firstOutcomeStable', True),
                                  'clean-after-down': _clean('owner')},
}


def verdict(scenario, row, version):
    """Return the failed check names of one recorded row."""
    if row.get('error'):
        return ['driver:' + row['error']]
    failed = [name for name, check in CHECKS[scenario].items() if not check(row)]
    if row.get('foreign', {}).get('unchanged') is not True:
        failed.append('foreign-unchanged')
    runs = row.get('runs', [])
    required = {'owner'}
    if scenario in ('owner-cancel-attached', 'attached-failure-expiry', 'failure-then-cancellation'):
        required.add('attached')
    if scenario == 'attached-failure-expiry':
        required.add('expiring')
    if scenario == 'collision' and row.get('facts', {}).get('peerIssuedRuns'):
        required.add('peer')
    if any(not _run_id(_run(row, role).get('runId')) for role in required):
        failed.append('run-id')
    if not _nonempty(row.get('sourceRevision')):
        failed.append('source-revision')
    if any(_version(run.get('toolVersion')) != _version(version)
           for run in runs if run.get('runId') or run.get('toolVersion') is not None):
        failed.append('tool-version')
    issued = [run for run in runs if run.get('runId') is not None]
    if any(not _run_id(run['runId']) for run in issued) and 'run-id' not in failed:
        failed.append('run-id')
    identities = {cid if _nonempty(cid := run.get('toolContentIdentity')) else None for run in issued}
    if issued and (None in identities or len(identities) != 1):
        failed.append('tool-content-identity')
    if any(not _run_id(run.get('environmentId')) for run in issued):
        failed.append('environment-id')
    if any(run.get('environmentId') != _run(row, 'owner').get('environmentId')
           for run in issued if run.get('role') in ('attached', 'expiring')):
        failed.append('shared-environment-id')
    if any(not _nonempty(run.get('attemptId')) for run in issued):
        failed.append('attempt-id')
    if any(not isinstance(ids := run.get('diagnosticIds'), list) or not ids or not all(map(_nonempty, ids))
           for run in issued):
        failed.append('diagnostic-ids')
    if any(not isinstance(run.get('startup'), dict) or run['startup'].get('override') != 'not-overridden'
           for run in issued):
        failed.append('not-overridden')
    if any(not _startup_fields(run.get('startup')) for run in issued) and 'default-600-elapsed' not in failed:
        failed.append('default-startup-deadline')
    if any(run.get('firstOutcomeStable') is not True for run in issued) and 'first-outcome-stable' not in failed:
        failed.append('first-outcome-stable')
    return failed


def render(summary):
    tool, source = summary['tool'], summary['source']
    identity = tool['contentIdentity']
    identities = (', '.join('`' + item + '`' for item in identity)
                  if isinstance(identity, list) else '`' + identity + '`' if _nonempty(identity) else '')
    lines = [f"# Story 2.10 local lifecycle scenarios (Builds {tool.get('version') or 'unverified'})", '',
             f"Parties `{source.get('revision') or 'unverified'}`, nested Builds `{source.get('buildsRevision') or 'unverified'}`,"
             ' package mode, local execution context.',
             'Tool content identity ' + (identities or 'unavailable') + ('' if isinstance(identity, str) else ' (no single verified identity)') + '.',
             'Generated by `eng/lifecycle-qualification/scenarios.py`; `summary.json` holds every field.', '',
             '| Scenario | Verdict | Owner run | Environment | First outcome (cause) | Startup effective / actual / override | Retention at exit → cleanup | Leftovers | Foreign unchanged |',
             '|---|---|---|---|---|---|---|---|---|']
    for row in summary['rows']:
        owner = _run(row, 'owner')
        startup = owner.get('startup') or {}
        actual, leftovers = startup.get('actualDurationSeconds'), owner.get('leftovers')
        lines.append('| {} | {}{} | `{}` | `{}` | {} ({}) | {} / {} / {} | {} → {} | {} | {} |'.format(
            row['scenario'], row['verdict'], ' (flaky)' if row.get('flaky') else '', owner.get('runId'), owner.get('environmentId'),
            owner.get('outcome'), owner.get('cause'), startup.get('effectiveSeconds'),
            round(actual, 1) if _number(actual) else None, startup.get('override'), owner.get('retentionAtExit'),
            owner.get('cleanup'), len(leftovers) if isinstance(leftovers, list) else None, row.get('foreign', {}).get('unchanged')))
    lines += ['', 'Failed checks: ' + ('; '.join(row['scenario'] + ': ' + ', '.join(row['failedChecks'])
                                                for row in summary['rows'] if row['failedChecks']) or 'none') + '.', '']
    residue = summary.get('residue', {})
    if error := residue.get('error'):
        lines += ['Final cleanup inventory unavailable. ' + error + '.', '']
    elif residue.get('listedIssuedRuns') or residue.get('issuedContainers'):
        owners = ', '.join('`' + run_id + '`' for run_id in residue['listedIssuedRuns']) or 'none'
        lines += [f"Final cleanup residue. Listed issued runs {owners}. Issued containers {residue['issuedContainers']}.", '']
    if summary.get('interrupted'):
        lines += ['Campaign interrupted. Unstarted scenarios are marked not-run.', '']
    lines += ['CI identities are counted, not re-run: the Story 2.8 hosted Parties runs '
              + ', '.join('[{}]({})'.format(url.rsplit('/', 1)[1], url) for url in CI_RUNS) + '.',
              'The CI part of Story 2.10 and the Platform-accepted tool record (and pins) wait for Story 2.14 and CiCd story 21.', '']
    return '\n'.join(lines)


# ---- Live driver ----

class Driver:
    def __init__(self, checkout, work):
        self.checkout, self.work = checkout, work
        self.env = {key: value for key, value in os.environ.items()
                    if key not in ('CI', 'GITHUB_ACTIONS', 'XDG_DATA_HOME') and not key.startswith(('GITHUB_', 'RUNNER_'))}
        tools_path = str(Path.home() / '.dotnet/tools')  # pwsh for Builds props.
        self.env['PATH'] = os.pathsep.join(filter(None, (tools_path, self.env.get('PATH'))))
        self.env.update(MSBUILDDISABLENODEREUSE='1', DOTNET_CLI_USE_MSBUILD_SERVER='0', DOTNET_NOLOGO='1', NO_COLOR='1')
        self.ids, self.owners, self.downed, self.procs, self.paused, self.sequence = set(), [], set(), [], [], 0
        self.current = {}

    def git(self, *args, cwd=None):
        return subprocess.run(['git', '-c', 'core.commitGraph=false', *args], cwd=cwd or self.checkout, env=self.env,
                              capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=60, check=True).stdout.strip()

    def preflight(self):
        gitlink = self.git('rev-parse', 'HEAD:references/Hexalith.Builds')
        if self.git('status', '--porcelain', '--untracked-files=no'):
            raise SystemExit('The checkout has tracked changes.')
        builds_dir = self.checkout / 'references/Hexalith.Builds'
        if not builds_dir.is_dir():
            raise SystemExit('Initialize references/Hexalith.Builds at its gitlink first.')
        if self.git('rev-parse', 'HEAD', cwd=builds_dir) != gitlink:
            raise SystemExit('Initialize references/Hexalith.Builds at its gitlink first.')
        if self.git('status', '--porcelain', '--untracked-files=no', cwd=builds_dir):
            raise SystemExit('references/Hexalith.Builds has tracked changes.')
        manifest_path = self.checkout / MANIFEST
        if not manifest_path.is_file():
            raise SystemExit('Module manifest is missing.')
        manifest = read_json(self.checkout / '.config/dotnet-tools.json')
        tools = manifest.get('tools') if isinstance(manifest, dict) else None
        cli = tools.get('hexalith.builds.module.cli') if isinstance(tools, dict) else None
        raw_version = cli.get('version') if isinstance(cli, dict) else None
        if not isinstance(raw_version, str) or not raw_version.strip():
            raise SystemExit('Tool manifest is missing hexalith.builds.module.cli version.')
        version = raw_version.strip()
        restore = subprocess.run(['dotnet', 'tool', 'restore'], cwd=self.checkout, env=self.env,
                                 capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=900)
        if restore.returncode != 0:
            raise SystemExit(f'dotnet tool restore failed (exit {restore.returncode}).')
        raw_packages = self.env.get('NUGET_PACKAGES')
        packages = Path(raw_packages) if raw_packages else Path.home() / '.nuget/packages'
        if not packages.is_absolute():
            packages = self.checkout / packages
        packages = packages.resolve()
        dlls = sorted((packages / 'hexalith.builds.module.cli' / version.lower() / 'tools').glob('*/any/Hexalith.Builds.Module.Cli.dll'))
        if len(dlls) != 1:
            raise SystemExit('Expected exactly one restored hexalith-module entry assembly.')
        self.dll = dlls[0]  # Launched directly so the owner tool is its own process-group leader.
        version_run = subprocess.run(['dotnet', str(self.dll), '--version'], cwd=self.checkout, env=self.env,
                                     capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=60)
        if version_run.returncode != 0:
            raise SystemExit('The restored tool failed to report its version.')
        build = version_run.stdout.strip()
        if build.split('+')[0].lower() != version.lower():
            raise SystemExit('The restored tool does not report the manifest version.')
        self.manifest_hash = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
        return {'revision': self.git('rev-parse', 'HEAD'), 'buildsRevision': gitlink, 'manifestSha256': self.manifest_hash}, \
            {'version': version, 'build': build}

    def prepare(self):
        """Prepare package-mode imports and build both suites before any service starts."""
        try:
            suites = manifest_suites(read_json(self.checkout / MANIFEST))
        except ValueError as error:
            raise SystemExit(str(error)) from None
        code, output = self.tool('prepare-build', '--manifest', MANIFEST, '--mode', 'package',
                                 '--workspace', str(self.work / 'prepared'), timeout=900)
        if code != 0:
            raise SystemExit('prepare-build refused: ' + ', '.join(rule_ids(output)))
        preparation = output.get('buildPreparation') if isinstance(output, dict) else None
        env_updates = preparation.get('environment') if isinstance(preparation, dict) else None
        mapping_hash = preparation.get('mappingHash') if isinstance(preparation, dict) else None
        if (not isinstance(env_updates, dict)
                or not all(isinstance(k, str) and isinstance(v, str) for k, v in env_updates.items())
                or not isinstance(mapping_hash, str) or not mapping_hash.strip()):
            raise SystemExit('prepare-build returned invalid buildPreparation metadata.')
        environment = {**self.env, **env_updates}
        for suite in suites:
            log = self.work / ('build-' + Path(suite).stem + '.log')
            with log.open('w', encoding='utf-8') as stream:
                result = subprocess.run(['dotnet', 'build', suite, '-c', 'Release', '-nodeReuse:false',
                                         '-p:UseHexalithProjectReferences=false', '-p:UseNuGetDeps=true'],
                                        cwd=self.checkout, env=environment, stdout=stream, stderr=subprocess.STDOUT, timeout=1800)
            if result.returncode != 0:  # A product defect: stop before any service starts, and report it.
                codes = sorted(set(re.findall(r'error ([A-Z]+[0-9]+)', log.read_text(encoding='utf-8', errors='replace'))))
                raise SystemExit(f'{Path(suite).stem} does not build in package mode ({", ".join(codes)}); see {log.name}.')
        return mapping_hash

    def tool(self, *args, timeout=300):
        result = subprocess.run(['dotnet', str(self.dll), *args, '--output', 'json'], cwd=self.checkout, env=self.env,
                                stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding='utf-8', errors='replace',
                                timeout=timeout, start_new_session=True, preexec_fn=_unblock_signals)
        return result.returncode, last_json(result.stdout)

    def launch(self, label, *args, attachment_owner=None, attachment_hold=None, known_attachments=()):
        self.sequence += 1
        if label in self.current:
            raise Failure('duplicate role ' + label)
        known = self.states() if label in ('owner', 'peer') else set()
        stem = self.work / f'{self.sequence:02d}-{label}'
        blocked = signal.pthread_sigmask(signal.SIG_BLOCK, _SIGNALS)
        try:
            with open(str(stem) + '.json', 'w', encoding='utf-8') as stdout, open(str(stem) + '.log', 'w', encoding='utf-8') as stderr:
                proc = subprocess.Popen(['dotnet', str(self.dll), *args, '--output', 'json'], cwd=self.checkout, env=self.env,
                                        stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr, start_new_session=True,
                                        preexec_fn=_unblock_signals)
            self.procs.append(proc)
            self.current[label] = {'label': label, 'proc': proc, 'stdout': Path(str(stem) + '.json'), 'knownStates': known}
            if attachment_owner is not None:
                self.current[label].update(attachmentOwner=attachment_owner, attachmentHold=attachment_hold,
                                           knownAttachments=known_attachments)
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, blocked)
        return self.current[label]

    def poll(self, check, seconds, proc=None, what='condition'):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            exited = proc is not None and proc.poll() is not None
            value = check()
            if value:
                return value
            if exited:
                raise Failure(what + ': process exited first')
            time.sleep(0.5)
        raise Failure(what + ': timed out')

    def states(self):
        return {path.stem for path in STATE.glob('*.json')}

    def group(self, pid):
        if not isinstance(pid, int) or isinstance(pid, bool) or pid <= 0:
            return None
        try:
            return os.getpgid(pid)
        except OSError:
            return None

    def provisioning_ids(self, proc):
        """Read the provisioning locks opened by this exact CLI process."""
        if proc.poll() is not None:
            return set()
        diagnostics = DIAGNOSTICS.resolve()
        locks = set()
        try:
            for descriptor in Path(f'/proc/{proc.pid}/fd').iterdir():
                try:
                    target = descriptor.readlink()
                except (FileNotFoundError, PermissionError, ProcessLookupError):  # Closed or unreadable during scan.
                    continue
                if target.name == 'provisioning.lock' and target.parent.parent == diagnostics:
                    locks.add(target.parent.name)
        except (FileNotFoundError, PermissionError, ProcessLookupError):  # Exited or unreadable during scan.
            pass
        return locks if proc.poll() is None else set()

    def bind_reported_owner(self, run, output):
        run_id = output.get('runId')
        if not run.get('runId') and _run_id(run_id) and run_id not in self.ids and run_id not in run['knownStates']:
            state = read_json(STATE / (run_id + '.json'))
            self.bind(run, run_id, state.get('environmentId') if isinstance(state, dict) else None)

    def discover(self, proc, known):
        if proc.poll() is not None:
            return None
        provisioning = self.provisioning_ids(proc)
        found = []
        for stem in self.states() - known - self.ids:
            if not _run_id(stem):
                continue
            state = read_json(STATE / (stem + '.json'))
            context = state.get('executionContext') if isinstance(state, dict) else None
            if (isinstance(state, dict) and state.get('runId') == stem
                    and str(state.get('manifestHash', '')).lower() == self.manifest_hash
                    and isinstance(context, dict) and context.get('kind') == 'local'
                    and (stem in provisioning or self.group(state.get('appHostProcessId')) == proc.pid)):
                found.append(state)
        return found[0] if len(found) == 1 else None

    def bind(self, run, run_id, environment_id, owner=True):
        if not _run_id(run_id):
            raise Failure('invalid run id')
        run.update(runId=run_id, environmentId=environment_id)
        self.ids.add(run_id)
        if owner:
            self.owners.append(run_id)

    def control(self, run, action):
        directory = CONTROLS / run['runId']
        directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        temporary = directory / '.control.json.tmp'
        temporary.write_text(json.dumps({'runId': run['runId'], **run.get('lineage', {}), 'action': action}), encoding='utf-8')
        os.replace(temporary, directory / 'control.json')

    def owner(self, label='owner', *extra):
        run = self.launch(label, 'test', '--manifest', MANIFEST, '--mode', 'package', '--profile', OWNER, *extra)
        state = self.starting(run, lambda: self.discover(run['proc'], run['knownStates']), 300, ' run id')
        self.bind(run, state['runId'], state.get('environmentId'))
        self.control(run, 'wait')  # The fixture requires its control file when the suite starts.
        return run

    def starting(self, run, check, seconds, what):
        try:
            return self.poll(check, seconds, run['proc'], run['label'] + what)
        except InventoryFailure:
            raise
        except Failure as failure:
            if run.get('executing') or str(failure) != f"{run['label']}{what}: process exited first":
                raise
            code = run['proc'].poll()
            if not code:
                raise
            rules = rule_ids(self.read_output(run)) or ['no rule id']
            raise Refused(run['label'] + ' refused before execution: ' + ', '.join(rules)) from None

    def ready(self, run, seconds=900):
        self.starting(run, lambda: (CONTROLS / run['runId'] / 'execution-ready.json').exists(), seconds, ' execution')
        run['executing'] = True

    def attachments(self, owner):
        path = DIAGNOSTICS / owner['runId'] / 'attachments.json'
        try:
            document = json.loads(path.read_text(encoding='utf-8'))
        except FileNotFoundError:
            if not path.is_symlink():
                return []  # No attachment has been recorded yet.
            raise InventoryFailure('Runner attachments ledger is unreadable') from None
        except OSError:
            raise InventoryFailure('Runner attachments ledger is unreadable') from None
        except ValueError:
            raise InventoryFailure('Runner attachments JSON is invalid') from None
        entries = document.get('attachments') if isinstance(document, dict) else None
        if (not isinstance(entries, list)
                or any(not isinstance(item, dict) or not _run_id(item.get('attachedRunId')) for item in entries)
                or len({item['attachedRunId'] for item in entries}) != len(entries)):
            raise InventoryFailure('Runner attachments JSON is invalid')
        return entries

    def attachment(self, owner, run):
        return next((item for item in self.attachments(owner) if item.get('attachedRunId') == run['runId']), None)

    def attached(self, owner, hold, label='attached'):
        known = {item['attachedRunId'] for item in self.attachments(owner)}
        run = self.launch(label, 'test', '--manifest', MANIFEST, '--mode', 'package', '--profile', ATTACHED,
                          '--attach-to', owner['runId'], '--hold-seconds', str(hold),
                          attachment_owner=owner['runId'], attachment_hold=hold, known_attachments=known)
        entry = self.starting(run, lambda: self.new_attached_entry(owner, known, hold), 120, ' run id')
        self.bind(run, entry.get('attachedRunId'), entry.get('environmentId'), owner=False)
        if not all(_nonempty(entry.get(key)) for key in ('environmentId', 'originalAttachmentRequestId')):
            raise InventoryFailure('Runner attachment lineage is invalid')
        run.update(admitted=hold_view(entry), lineage={'ownerRunId': owner['runId'], 'environmentId': entry['environmentId'],
                                                       'originalAttachmentRequestId': entry['originalAttachmentRequestId']})
        self.control(run, 'wait')
        return run

    def new_attached_entry(self, owner, known, hold):
        entries = []
        for item in self.attachments(owner):
            execution = item.get('execution')
            run_id = item.get('attachedRunId')
            if (isinstance(execution, dict) and execution.get('profile') == ATTACHED and execution.get('mode') == 'package'
                    and str(execution.get('manifestHash', '')).lower() == self.manifest_hash
                    and item.get('requestedHoldSeconds') == hold and item.get('ownerRunId') == owner['runId']
                    and _run_id(run_id) and run_id not in known and run_id not in self.ids):
                entries.append(item)
        if len(entries) > 1:
            raise InventoryFailure('Runner attachment admission is ambiguous')
        return entries[0] if entries else None

    def bind_reported_attachment(self, run, output):
        if run.get('runId') or not (owner := run.get('attachmentOwner')):
            return
        known = run['knownAttachments']
        attachment = self.reported_attachment(owner, output)
        run_id = attachment.get('attachedRunId') if output.get('attachment') is not None else output.get('runId')
        if _run_id(run_id) and run_id != owner and run_id not in self.ids and run_id not in known:
            self.bind(run, run_id, attachment.get('environmentId'), owner=False)
        else:
            # A process killed before printing its result can still leave a uniquely identifiable admission.
            try:
                entry = self.new_attached_entry({'runId': owner}, known, run['attachmentHold'])
            except InventoryFailure:
                return  # Do not guess ownership. The owner down and residue checks still run.
            if entry:
                self.bind(run, entry['attachedRunId'], entry.get('environmentId'), owner=False)

    @staticmethod
    def reported_attachment(owner_run_id, output):
        item = output.get('attachment')
        if (isinstance(item, dict) and item.get('ownerRunId') == owner_run_id
                and _run_id(item.get('attachedRunId')) and item['attachedRunId'] != owner_run_id):
            return item
        return {}

    def admit(self, owner, hold, *extra):
        # A terminal signal must not land between admission and registration of the new hold.
        blocked = signal.pthread_sigmask(signal.SIG_BLOCK, _SIGNALS)
        try:
            code, output = self.tool('attach', '--owner-run-id', owner['runId'], '--mode', 'package',
                                     '--composition-identity', self.manifest_hash, '--hold-seconds', str(hold), *extra)
            if attachment := self.reported_attachment(owner['runId'], output):
                self.ids.add(attachment['attachedRunId'])
            return code, output
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, blocked)

    def docker_inventory(self, *args):
        try:
            return subprocess.run(['docker', 'ps', *args], capture_output=True, text=True, encoding='utf-8', errors='replace',
                                  timeout=60, env=self.env, check=True).stdout.splitlines()
        except (OSError, subprocess.SubprocessError) as error:
            raise InventoryFailure('Docker inventory failed (' + type(error).__name__ + ')') from None

    def containers(self, run_id):
        return self.docker_inventory('-aq', '--no-trunc', '--filter', 'label=hexalith.g4.run=' + run_id)

    def listing(self, run_id=None):
        try:
            code, output = self.tool('list')
        except (OSError, subprocess.SubprocessError) as error:
            raise InventoryFailure('Runner inventory failed (' + type(error).__name__ + ')') from None
        if code != 0:
            detail = ', '.join(rule_ids(output)) or f'exit {code}'
            raise InventoryFailure('Runner inventory failed (' + detail + ')')
        entries = output.get('environments')
        if (not isinstance(entries, list)
                or any(not isinstance(entry, dict) or not _run_id(entry.get('ownerRunId'))
                       or any(entry.get(key) is not None and (not isinstance(entry[key], list)
                                  or not all(map(_run_id, entry[key])))
                              for key in ('attachedRunIds', 'failureRunIds'))
                       for entry in entries)
                or len({entry['ownerRunId'] for entry in entries}) != len(entries)):
            raise InventoryFailure('Runner inventory JSON is invalid')
        if run_id is None:
            return entries
        return next(({key: entry.get(key) for key in ('retention', 'cleanup', 'failureRunIds', 'attachedRunIds')}
                     for entry in entries if entry['ownerRunId'] == run_id), None)

    def foreign(self):
        rows = self.docker_inventory('-a', '--no-trunc', '--format', '{{.ID}}\t{{.State}}\t{{.Label "hexalith.g4.run"}}')
        containers = []
        for row in rows:
            parts = row.split('\t', 2)
            run_label = parts[2] if len(parts) == 3 else ''
            state = parts[1] if len(parts) >= 2 else ''
            if run_label not in self.ids:
                containers.append((parts[0], state))
        containers.sort()
        entries = sorted(
            (entry['ownerRunId'], str(entry.get('retention') or ''), str(entry.get('cleanup') or ''),
             tuple(sorted(str(item) for item in (entry.get('attachedRunIds') or ()))),
             tuple(sorted(str(item) for item in (entry.get('failureRunIds') or ()))))
            for entry in self.listing() if entry['ownerRunId'] not in self.ids)
        return {'containers': containers, 'list': entries}

    def result(self, run_id):
        doc = read_json(DIAGNOSTICS / run_id / 'test-result.json')
        if doc is not None and (not isinstance(doc, dict) or doc.get('schema') != 'hexalith.test-result.v1'):
            raise InventoryFailure('Runner test result schema is invalid')
        return extract(doc)

    def checked_result(self, run):
        result = self.result(run['runId'])
        if result is not None:
            environment = run.get('environmentId')
            owner = run.get('attachmentOwner', run['runId'])
            if (result.get('runId') != run['runId'] or not _run_id(result.get('environmentId'))
                    or (environment is not None and result['environmentId'] != environment)
                    or result.get('ownerRunId') != owner):
                raise InventoryFailure('Runner test result does not match the issued run')
        return result

    def recorded(self, run_id):
        """The first terminal outcome, published before cleanup and while holds still run."""
        document = read_json(DIAGNOSTICS / run_id / 'selected-test.json')
        status = document.get('terminalStatus') if isinstance(document, dict) else None
        return {'completed': 'passed', 'failed': 'failed', 'cancelled': 'cancelled'}.get(status) if isinstance(status, str) else None

    @staticmethod
    def read_output(run):
        try:
            return last_json(run['stdout'].read_text(encoding='utf-8', errors='replace'))
        except OSError:
            return {}

    def bind_reported_run(self, run, output):
        if run['label'] in ('owner', 'peer'):
            self.bind_reported_owner(run, output)
        else:
            self.bind_reported_attachment(run, output)

    def settle(self, run, seconds=900):
        try:
            run['exitCode'] = run['proc'].wait(seconds)
        except subprocess.TimeoutExpired:
            raise Failure(run['label'] + ' did not exit') from None
        output = self.read_output(run)
        run.update(output=output, ruleIds=rule_ids(output), reasons=reasons(output))
        self.bind_reported_run(run, output)
        if run.get('runId'):
            run['first'] = self.checked_result(run)
            if run.get('environmentId') is None:
                run['environmentId'] = (run['first'] or {}).get('environmentId')
            if run['runId'] in self.owners:
                run['containersAtExit'] = len(self.containers(run['runId']))
                run['listedAtExit'] = self.listing(run['runId'])
        return run

    def close(self, run):
        blocked = signal.pthread_sigmask(signal.SIG_BLOCK, _SIGNALS)
        try:
            code, _ = self.tool('down', '--run-id', run['runId'], timeout=600)
            if code == 0:
                self.downed.add(run['runId'])
            run['downExitCode'] = code
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, blocked)
        run.update(final=self.checked_result(run), containersAfter=len(self.containers(run['runId'])),
                   listedAfter=self.listing(run['runId']) is not None)
        for attached in self.current.values():
            if attached.get('attachmentOwner') == run['runId'] and attached.get('runId') and 'first' in attached:
                attached['final'] = self.checked_result(attached)
        return run

    def sigint(self, run, group=False):
        proc = run['proc']
        if proc.poll() is not None:
            return
        try:
            (os.killpg if group else os.kill)(proc.pid, signal.SIGINT)  # The only cooperative signal.
        except ProcessLookupError:
            pass

    def pause(self, run):
        def starting():
            state = read_json(STATE / (run['runId'] + '.json'))
            if not isinstance(state, dict):
                return None
            if str(state.get('status')).lower() != 'starting':
                raise Failure('startup window missed')
            pid = state.get('appHostProcessId')
            if not isinstance(pid, int) or isinstance(pid, bool) or pid <= 0:
                return None
            return pid if self.containers(run['runId']) else None
        pid = self.starting(run, starting, 600, ' partial startup')
        tag = ('HEXALITH_G4_RUN_ID=' + run['runId']).encode()
        pidfd = None
        use_pidfd = hasattr(os, 'pidfd_open') and hasattr(signal, 'pidfd_send_signal')
        try:
            if use_pidfd:
                pidfd = os.pidfd_open(pid)
            if self.group(pid) != run['proc'].pid or tag not in Path(f'/proc/{pid}/environ').read_bytes().split(b'\0'):
                raise Failure('the starting AppHost is not owned by this run')
            blocked = signal.pthread_sigmask(signal.SIG_BLOCK, _SIGNALS)
            try:
                if pidfd is not None:
                    signal.pidfd_send_signal(pidfd, signal.SIGSTOP)
                    self.paused.append(('pidfd', pidfd))
                    pidfd = None
                else:
                    os.kill(pid, signal.SIGSTOP)
                    self.paused.append(('pid', pid))
            finally:
                signal.pthread_sigmask(signal.SIG_SETMASK, blocked)
        except OSError:
            raise Failure('the starting AppHost could not be paused') from None
        finally:
            if pidfd is not None:
                os.close(pidfd)
        return pid

    def resume(self):
        for target in self.paused:
            kind, value = target if isinstance(target, tuple) else ('pid', target)
            try:
                if kind == 'pidfd':
                    signal.pidfd_send_signal(value, signal.SIGCONT)
                else:
                    os.kill(value, signal.SIGCONT)
            except OSError:
                pass
            finally:
                if kind == 'pidfd':
                    try:
                        os.close(value)
                    except OSError:
                        pass
        self.paused.clear()

    def release(self):
        """Stop every launched process and run down for every issued owner; safe to repeat."""
        blocked = signal.pthread_sigmask(signal.SIG_BLOCK, _SIGNALS)
        try:
            self._release()
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, blocked)

    def _release(self):
        self.resume()
        owners = [self.current[role] for role in ('owner', 'peer') if role in self.current]
        for run in owners:
            if not run.get('runId') and (state := self.discover(run['proc'], run['knownStates'])):
                self.bind(run, state['runId'], state.get('environmentId'))
        alive = [proc for proc in self.procs if proc.poll() is None]
        for proc in alive:
            try:
                os.killpg(proc.pid, signal.SIGINT)
            except (ProcessLookupError, PermissionError):
                pass
        for proc in alive:
            try:
                proc.wait(180)
            except subprocess.TimeoutExpired:
                for run in owners:
                    if run['proc'] is proc and not run.get('runId') and (state := self.discover(proc, run['knownStates'])):
                        self.bind(run, state['runId'], state.get('environmentId'))
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except (ProcessLookupError, PermissionError):
                    pass
                try:
                    proc.wait(30)
                except subprocess.TimeoutExpired:
                    pass
        self.procs[:] = [proc for proc in self.procs if proc.poll() is None]
        for run in self.current.values():
            if not run.get('runId'):
                self.bind_reported_run(run, self.read_output(run))
        for run_id in self.owners:
            if run_id not in self.downed:
                try:
                    code, _ = self.tool('down', '--run-id', run_id, timeout=600)
                    if code == 0:
                        self.downed.add(run_id)
                except (OSError, subprocess.SubprocessError):
                    pass  # Reported through residue; a later release retries.

    # ---- The nine rows. Each registers its runs by role and returns its facts. ----

    def success(self):
        owner = self.owner()
        self.ready(owner)
        self.control(owner, 'pass')
        self.close(self.settle(owner))
        return {}

    def failure(self):
        owner = self.owner()
        self.ready(owner)
        self.control(owner, 'fail')
        self.close(self.settle(owner))
        return {}

    def startup_timeout(self):
        owner = self.owner()
        self.pause(owner)
        self.settle(owner, 1200)  # The runner's own default 600 s deadline decides; no override.
        diagnostics = DIAGNOSTICS / owner['runId']
        facts = startup_failure_facts(read_json(diagnostics / 'startup-failure.json'), read_json(diagnostics / 'summary.json'))
        self.resume()
        self.close(owner)
        return facts

    def cancellation(self):
        owner = self.owner()
        self.ready(owner)
        self.sigint(owner, group=True)
        self.close(self.settle(owner, 600))
        return {}

    def collision(self):
        with socket.socket() as probe:
            probe.bind(('127.0.0.1', 0))
            port = str(probe.getsockname()[1])
        owner = self.owner('owner', '--eventstore-port', port)
        self.ready(owner)
        peer = self.settle(self.launch('peer', 'test', '--manifest', MANIFEST, '--mode', 'package', '--profile', OWNER,
                                       '--eventstore-port', port), 900)
        if peer.get('runId'):
            self.close(peer)
        names = any(item.get('ruleId') == 'HXR031' and owner['runId'] in str(item.get('message'))
                    for item in _diagnostics(peer['output']))
        untouched = self.unfinished(owner)
        self.control(owner, 'pass')
        self.close(self.settle(owner))
        return {'namesFirstRun': names, 'firstUnaffected': untouched, 'peerIssuedRuns': int('runId' in peer)}

    def owner_finish_hold(self):
        owner = self.owner()
        self.ready(owner)
        code, admitted = self.admit(owner, 600)
        hold = self.reported_attachment(owner['runId'], admitted)
        self.control(owner, 'pass')
        passed = self.poll(lambda: self.recorded(owner['runId']), 300, owner['proc'], 'owner first outcome')
        held = owner['proc'].poll() is None and (self.listing(owner['runId']) or {}).get('cleanup') == 'pending'
        refused_code, refused = self.admit(owner, 60)
        if leaked := self.reported_attachment(owner['runId'], refused):
            self.tool('attach', '--owner-run-id', owner['runId'], '--end', '--attached-run-id', leaked['attachedRunId'], '--outcome', 'cancelled')
        time.sleep(5)
        still = owner['proc'].poll() is None and bool(self.containers(owner['runId']))
        if code == 0 and hold.get('attachedRunId'):
            ended_code, ended = self.tool('attach', '--owner-run-id', owner['runId'], '--end',
                                          '--attached-run-id', str(hold['attachedRunId']), '--outcome', 'passed')
        else:
            ended_code, ended = 1, {}
        self.settle(owner)
        ended_hold = self.reported_attachment(owner['runId'], ended)
        facts = {'holdAdmitted': code == 0 and hold.get('ownerRunId') == owner['runId'], 'passedWhileHeld': passed == 'passed',
                 'cleanupPending': held and still, 'refusal': rule_ids(refused) + reasons(refused),
                 'refusalExitCode': refused_code, 'refusalAttached': refused.get('attachment') is not None,
                 'holdEnded': ended_code == 0 and ended_hold.get('attachedRunId') == hold.get('attachedRunId')
                 and ended_hold.get('outcome') == 'passed', 'hold': hold_view(ended_hold or None)}
        self.close(owner)
        return facts

    def owner_cancel_attached(self):
        owner = self.owner()
        self.ready(owner)
        attached = self.attached(owner, 600)
        self.ready(attached)
        self.sigint(owner)  # The owner tool alone, so the runner orders withdrawal before teardown itself.
        self.settle(attached, 600)
        self.settle(owner, 600)
        end = hold_view(self.attachment(owner, attached)) or {}
        teardown = (owner.get('first') or {}).get('cleanupObservedAt')
        try:
            before_teardown = bool(end.get('endedAtUtc') and teardown and utc(end['endedAtUtc']) <= utc(teardown))
        except (ValueError, TypeError):
            before_teardown = False
        facts = {'attachedEnd': [end.get('outcome'), end.get('endReason')], 'hold': end,
                 'withdrawnBeforeTeardown': before_teardown}
        self.close(owner)
        return facts

    def attached_failure_expiry(self):
        owner = self.owner()
        self.ready(owner)
        attached = self.attached(owner, 600)
        expiring = self.attached(owner, SHORT_HOLD, 'expiring')
        self.ready(attached)
        self.control(attached, 'fail')
        self.settle(attached, 600)
        listed = self.listing(owner['runId']) or {}
        untouched = self.unfinished(owner)
        self.settle(expiring, SHORT_HOLD + 400)
        end = hold_view(self.attachment(owner, expiring)) or {}
        retry_code, retry = self.admit(owner, SHORT_HOLD, '--attachment-request-id', expiring['lineage']['originalAttachmentRequestId'])
        if leaked := self.reported_attachment(owner['runId'], retry):
            self.tool('attach', '--owner-run-id', owner['runId'], '--end', '--attached-run-id', leaked['attachedRunId'], '--outcome', 'cancelled')
        after_retry = hold_view(self.attachment(owner, expiring)) or {}
        self.control(owner, 'pass')
        self.settle(owner)
        admitted_expiry = (expiring.get('admitted') or {}).get('expiresAtUtc')
        facts = {'retainedAfterAttachedFailure': listed.get('retention') == 'failure-retained'
                 and attached['runId'] in (listed.get('failureRunIds') or []),
                 'ownerUntouched': untouched, 'expiryEnd': [end.get('outcome'), end.get('endReason')],
                 'expiryUnchanged': _nonempty(admitted_expiry)
                 and admitted_expiry == end.get('expiresAtUtc') and end == after_retry,
                 'retryRefused': retry_code != 0 and retry.get('attachment') is None and 'HXR036' in rule_ids(retry),
                 'retryReasons': reasons(retry), 'hold': end}
        self.close(owner)
        return facts

    def unfinished(self, owner):
        state = read_json(STATE / (owner['runId'] + '.json'))
        return (owner['proc'].poll() is None and self.recorded(owner['runId']) is None
                and isinstance(state, dict) and str(state.get('status')).lower() == 'ready')

    def failure_then_cancellation(self):
        owner = self.owner()
        self.ready(owner)
        attached = self.attached(owner, 600)
        self.ready(attached)
        self.control(attached, 'fail')
        self.settle(attached, 600)
        listed_before = self.listing(owner['runId']) or {}
        before, retained = hold_view(self.attachment(owner, attached)), listed_before.get('retention')
        self.sigint(owner)
        self.settle(owner, 600)
        listed_after = self.listing(owner['runId']) or {}
        after, kept = hold_view(self.attachment(owner, attached)), listed_after.get('retention')
        second_code, second = self.tool('attach', '--owner-run-id', owner['runId'], '--end', '--attached-run-id', attached['runId'],
                                        '--outcome', 'cancelled')
        facts = {'attachmentUnchanged': before is not None and before == after and before.get('outcome') == 'failed',
                 'retentionUnchanged': retained == kept == 'failure-retained' and attached['runId'] in (listed_after.get('failureRunIds') or []),
                 'secondEndFirstOutcome': second_code == 0 and before is not None and hold_view(second.get('attachment')) == before,
                 'hold': after}
        self.close(owner)
        return facts

    def row(self, scenario, revision, version):
        before, after = None, None
        started, self.current, facts, error, refused = now(), {}, {}, None, False
        interrupted = False
        try:
            try:
                before = self.foreign()
                facts = getattr(self, scenario.replace('-', '_'))()
            except Exception as failure:  # Recorded as a failed row; the campaign continues unless refused.
                error = str(failure) if isinstance(failure, Failure) else type(failure).__name__
                refused = isinstance(failure, Refused)
            finally:
                self.release()
        except KeyboardInterrupt:
            interrupted, error = True, 'interrupted'
        if error:
            try:
                for run in self.current.values():
                    self.observe(run)
            except KeyboardInterrupt:
                interrupted, error = True, 'interrupted'
        try:
            after = self.foreign()
        except InventoryFailure as failure:
            error = error or str(failure)
        except KeyboardInterrupt:
            interrupted, error = True, 'interrupted'
        row = {'scenario': scenario, 'startedAt': started, 'finishedAt': now(), 'sourceRevision': revision,
               'runs': [summarize(role, run) for role, run in self.current.items()], 'facts': facts}
        if error:
            row.update(error=error, refusal=refused)
        if interrupted:
            row['interrupted'] = True
        row['foreign'] = {'unchanged': before == after if before is not None and after is not None else None,
                          'containers': len(after['containers']) if after is not None else None,
                          'listEntries': len(after['list']) if after is not None else None}
        row['failedChecks'] = verdict(scenario, row, version)
        row['verdict'] = 'failed' if row['failedChecks'] else 'passed'
        return row

    def observe(self, run):
        """Complete a run's record after an interrupted row; release already stopped it and ran down."""
        try:
            if 'exitCode' not in run:
                self.settle(run, 30)
            if run.get('runId') in self.owners and 'final' not in run:
                self.close(run)
        except Exception:  # noqa: BLE001 - best effort; the row is already failed.
            pass

    def residue(self):
        listed = set()
        for entry in self.listing():
            listed.add(entry['ownerRunId'])
            for key in ('attachedRunIds', 'failureRunIds'):
                listed.update(entry.get(key) or ())
        return {'listedIssuedRuns': sorted(listed & self.ids),
                'issuedContainers': sum(len(self.containers(run_id)) for run_id in sorted(self.ids))}


def summarize(role, run):
    first = run.get('first') or {}
    final = (run['final'] or {}) if 'final' in run else first
    terminal = ('outcome', 'cause', 'recordedAt')
    stable = all(first.get(key) is not None and first.get(key) == final.get(key) for key in terminal)
    listed = run.get('listedAtExit')
    exit_listing = {'listedAtExit': listed is not None} if 'listedAtExit' in run else {}
    return {'role': role, 'runId': run.get('runId'), 'environmentId': run.get('environmentId') or first.get('environmentId'),
            'attemptId': first.get('attemptId'), 'toolVersion': first.get('toolVersion'),
            'toolContentIdentity': first.get('toolContentIdentity'), 'exitCode': run.get('exitCode'),
            'downExitCode': run.get('downExitCode'),
            'ruleIds': run.get('ruleIds', []), **{key: first.get(key) for key in terminal},
            'diagnosticIds': first.get('diagnosticIds', []), 'startup': first.get('startup'),
            'retentionAtExit': (listed or {}).get('retention') or first.get('retention'),
            **exit_listing, 'cleanupAtExit': (listed or {}).get('cleanup') or first.get('cleanup'),
            'leftoversAtExit': first.get('leftovers'),
            'containersAtExit': run.get('containersAtExit'), 'retention': final.get('retention'),
            'cleanup': final.get('cleanup'), 'leftovers': final.get('leftovers'), 'containersAfter': run.get('containersAfter'),
            'listedAfter': run.get('listedAfter'),
            'firstOutcomeStable': stable}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--checkout', required=True, type=Path, help='Parties worktree at the approved reference revision.')
    parser.add_argument('--evidence', required=True, type=Path, help='Directory for summary.json and README.md.')
    parser.add_argument('--work', type=Path, help='Private scratch directory for logs and prepared imports.')
    parser.add_argument('--scenario', action='append', choices=SCENARIOS, help='Run only these rows (repeatable).')
    parser.add_argument('--skip-prepare', action='store_true', help='Reuse an earlier package preparation.')
    arguments = parser.parse_args(argv)
    checkout = arguments.checkout.resolve()
    work = (arguments.work or checkout.parent / (checkout.name + '-lifecycle-work')).resolve()
    evidence = arguments.evidence.resolve()
    for first_name, first_path, second_name, second_path in (
            ('checkout', checkout, 'work', work),
            ('checkout', checkout, 'evidence', evidence),
            ('work', work, 'evidence', evidence)):
        if first_path == second_path or first_path.is_relative_to(second_path) or second_path.is_relative_to(first_path):
            raise SystemExit(f'--{first_name} and --{second_name} paths must be disjoint.')
    work.mkdir(parents=True, exist_ok=True, mode=0o700)
    if not arguments.skip_prepare:
        prepared = work / 'prepared'
        if prepared.is_symlink() or prepared.is_file():
            prepared.unlink()
        elif prepared.is_dir():
            shutil.rmtree(prepared)
    driver = Driver(checkout, work)
    rows, selected = [], list(dict.fromkeys(arguments.scenario)) if arguments.scenario else list(SCENARIOS)
    source, tool = {}, {}
    interrupted, finalizing = False, False

    def interrupt(_number, _frame):
        nonlocal interrupted
        first = not interrupted
        interrupted = True
        if first and not finalizing:
            raise KeyboardInterrupt

    handlers = {number: signal.getsignal(number) for number in _SIGNALS}
    try:
        try:
            for number in handlers:
                signal.signal(number, interrupt)
            source, tool = driver.preflight()
            source['mappingHash'] = None if arguments.skip_prepare else driver.prepare()
            for scenario in selected:
                row = driver.row(scenario, source['revision'], tool['version'])
                rows.append(row)
                if (row['failedChecks'] and not (row.get('refusal') or row.get('interrupted'))
                        and row.get('foreign', {}).get('unchanged') is not False):
                    retry = driver.row(scenario, source['revision'], tool['version'])
                    retry.update(flaky=not retry['failedChecks'], firstAttempt={key: row.get(key) for key in (
                        'failedChecks', 'error', 'runs', 'facts', 'foreign')})
                    rows[-1] = row = retry
                print(json.dumps({'scenario': scenario, 'verdict': row['verdict'], 'flaky': row.get('flaky', False),
                                  'failedChecks': row['failedChecks']}), flush=True)
                interrupted = interrupted or bool(row.get('interrupted'))
                if interrupted or row.get('refusal'):
                    break
        except KeyboardInterrupt:
            interrupted = True
        finally:
            finalizing = True
            blocked = signal.pthread_sigmask(signal.SIG_BLOCK, _SIGNALS)
            try:
                driver.release()
                residue = {'listedIssuedRuns': [], 'issuedContainers': 0}
                if tool:  # No owner can start until preflight has found the tool.
                    try:
                        residue = driver.residue()
                    except InventoryFailure as failure:
                        residue = {'listedIssuedRuns': None, 'issuedContainers': None, 'error': str(failure)}
                for run_id in driver.ids:
                    shutil.rmtree(CONTROLS / run_id, ignore_errors=True)
            finally:
                signal.pthread_sigmask(signal.SIG_SETMASK, blocked)
        reported_interruption = interrupted
        code = write_evidence(evidence, source, tool, rows, selected, residue, reported_interruption)
        if interrupted and not reported_interruption:
            return write_evidence(evidence, source, tool, rows, selected, residue, True)
        return code
    finally:
        for number, handler in handlers.items():
            signal.signal(number, handler)


def _finite_json(value):
    if isinstance(value, dict):
        return {key: _finite_json(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_finite_json(item) for item in value]
    return None if isinstance(value, float) and not math.isfinite(value) else value


def write_evidence(evidence, source, tool, rows, selected, residue, interrupted):
    rows.extend({'scenario': scenario, 'verdict': 'not-run', 'failedChecks': ['not-run'], 'runs': []}
                for scenario in selected[len(rows):])
    issued_runs = [run for row in rows for attempt in (row, row.get('firstAttempt') or {})
                   for run in attempt.get('runs', []) if run.get('runId')]
    identities = {
        (_version(run.get('toolVersion')), cid if _nonempty(cid := run.get('toolContentIdentity')) else None)
        for run in issued_runs
    }
    version, identity = next(iter(identities)) if len(identities) == 1 else (None, None)
    single_identity = _nonempty(version) and version == _version(tool.get('version')) and identity is not None
    identity_details = sorted({f'{version or "unknown version"} / {identity or "missing identity"}'
                               for version, identity in identities})
    summary = {'schema': 'hexalith.platform.story-2-10-local-lifecycle.v1', 'generatedAt': now(), 'executionContext': 'local',
               'mode': 'package', 'profiles': [OWNER, ATTACHED], 'source': source,
               'tool': {**tool, 'contentIdentity': identity if single_identity else identity_details},
               'ciRuns': list(CI_RUNS), 'deferred': 'CI part and Platform-accepted tool record wait for Story 2.14 and CiCd story 21.',
               'rows': rows, 'residue': residue,
               'passed': sum(row['verdict'] == 'passed' for row in rows), 'total': len(rows)}
    if interrupted:
        summary['interrupted'] = True
    evidence.mkdir(parents=True, exist_ok=True)
    summary = _finite_json(summary)
    (evidence / 'summary.json').write_text(json.dumps(summary, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    (evidence / 'README.md').write_text(render(summary), encoding='utf-8')
    if 'error' in residue:
        print(residue['error'], file=sys.stderr)
    clean = residue['listedIssuedRuns'] == [] and residue['issuedContainers'] == 0
    if not clean and 'error' not in residue:
        print('Final cleanup left issued runs or containers. See summary.json.', file=sys.stderr)
    if interrupted:
        return 130
    return 0 if clean and single_identity and summary['passed'] == len(rows) == len(selected) else 1


if __name__ == '__main__':
    raise SystemExit(main())
