"""Recovery and stop checks for the disposable two-replica fixture only."""
import base64
import json
import secrets
import time

from mfa_scenario import API, MASTER, RECOVERY, events, native_evidence, now, one
from prepare import canonical, digest, require, write_new
from recovery_watcher import poll

NODES = (0, 1)
LIMIT_MS = 300_000
FENCES = {'staging': 'fixture-stage', 'production': 'fixture-prod'}


class Stop(ValueError):
    """A fixed stop code, never a request, response or credential."""


class Window:
    """Synthetic authority. Count even an uncertain dispatch as a possible change."""
    def __init__(self, send):
        self.send = send
        self.fences = FENCES.copy()
        self.authority = True
        self.expires = now() + 900_000
        self.writes = 0
        self.frozen = False
        self.proven = False
        self.alerts = False
        self.uv = False
        self.timer = None
        self.custody = None
        self.service = None

    def check(self, switch=False):
        if self.frozen:
            raise Stop('frozen')
        if self.authority is not True:
            raise Stop('authority')
        if type(self.expires) is not int or now() >= self.expires:
            raise Stop('expiry')
        for name, fence in FENCES.items():
            if self.fences.get(name) != fence:
                raise Stop(name)
        if self.timer is not None and self.elapsed() >= LIMIT_MS:
            raise Stop('timeout')
        if self.custody is None:
            if self.proven is not True:
                raise Stop('recovery')
            if self.alerts is not True:
                raise Stop('alert')
            if switch and self.uv is not True:
                raise Stop('UV')

    def start(self, detected=None):
        require(self.timer is None, 'timer already running')
        lag = now() - detected if detected is not None else 0
        require(lag >= 0, 'detection clock')
        self.timer = time.monotonic_ns() - lag * 1_000_000
        self.check()

    def elapsed(self):
        return (time.monotonic_ns() - self.timer + 999_999) // 1_000_000

    def finish(self):
        elapsed = self.elapsed()
        self.check()
        self.timer = None
        return elapsed

    def __call__(self, replica, request, *, isolated=False):
        self.check()
        path = request['path']
        if request['method'] != 'GET' and not (request['method'] == 'POST' and 'form' in request
                and path in ('/realms/master/protocol/openid-connect/token',
                             '/realms/fixture-other/protocol/openid-connect/token')):
            if self.custody is not None and path not in (self.custody, self.custody + '/client-secret'):
                raise Stop('preflight scope')
            self.writes += 1
        if isolated:
            if 'form' in request:
                form = request['form']
                require(form['client_id'] == RECOVERY and form['grant_type'] == 'client_credentials',
                        'unexpected recovery grant')
            return self.send(replica, request, isolated=True)
        return self.send(replica, request)

    def hold(self, cause, public):
        self.frozen = True
        try:
            public()
            closed = True
        except Exception:
            closed = False
        return dict(disposition='HOLD', cause=cause, writes=self.writes, frozen=True,
                    tier=2 if self.writes else 0, publicVerified=closed, owner='Administrator',
                    withdrawal='private route only, separate approval' if cause in
                    ('unexpected access', 'drift', 'verification failure') or not closed else 'none')


def agree(copies):
    if len(copies) != 2 or copies[0] != copies[1]:
        raise Stop('replica disagreement')


def check_state(available, copies, expected, controls, denied):
    if available is not True:
        raise Stop('recovery unavailable')
    if denied is not True:
        raise Stop('unexpected access')
    agree(copies)
    if copies[0] != expected or controls is not True:
        raise Stop('drift')


def stop_cases(baseline, public):
    """Independent fault injections at the same dispatch boundary as real fixture writes."""
    def forbidden(*_):
        raise AssertionError('unexpected dispatch')

    rows = []
    before = baseline()
    agree(before)
    for changed in (False, True):
        faults = ['authority', 'expiry', *FENCES]
        faults += (['recovery unavailable', 'timeout', 'replica disagreement', 'unexpected access', 'drift']
                   if changed else ['recovery', 'alert'])
        for fault in faults:
            window = Window(forbidden)
            window.proven = fault != 'recovery'
            window.alerts = fault != 'alert'
            if changed:
                # Model a confirmed partial preparation on a private copy only.
                applied = []
                window.send = lambda _, request: applied.append(request['method'])
                window(0, dict(method='PUT', path=MASTER))
                require(applied == ['PUT'], 'preparation write')
                window.send = forbidden
            if fault == 'authority':
                window.authority = False
            if fault in FENCES:
                del window.fences[fault]
            if fault == 'expiry':
                window.expires = now()
            if fault == 'timeout':
                window.timer = time.monotonic_ns() - LIMIT_MS * 1_000_000
            try:
                copies = ['frozen', 'other' if fault == 'replica disagreement' else 'frozen']
                check_state(fault != 'recovery unavailable', copies, 'frozen', fault != 'drift',
                            fault != 'unexpected access')
                window(0, dict(method='PUT', path=MASTER))
            except Stop as exc:
                require(str(exc) == fault, 'wrong gate')
                row = window.hold(fault, public)
                require(row['publicVerified'] and row['writes'] == int(changed), 'stop failed')
                rows.append(row)
            try:
                window(0, dict(method='PUT', path=MASTER))
            except Stop as exc:
                require(str(exc) == 'frozen', 'containment failed')
    after = baseline()
    require(before == after and len(rows) == 15, 'Tier 0 drift')
    return dict(simulated=rows, before=before, after=after)


def continuity(api, password, expected, application):
    other = api.call(base='/admin/realms/fixture-other')
    require(digest(canonical(other)) == expected, 'unrelated drift')
    names = sorted(r['realm'] for r in api.call(base='/admin/realms'))
    require(names == ['fixture-other', 'master'], 'realm list')
    base = '/realms/fixture-other'
    issuer = api.call(base=base + '/.well-known/openid-configuration')['issuer']
    require(issuer.startswith('https://') and issuer.endswith(base), 'other issuer')
    status, result = application(api.replica, dict(method='POST', path=base + '/protocol/openid-connect/token',
        form=dict(client_id='admin-cli', grant_type='password', username='other', password=password, scope='openid')))
    require(status == 200, 'application sign-in')
    # Compare the direct TLS response with discovery. No shared application is exercised.
    info = json.loads(base64.urlsafe_b64decode(result['id_token'].split('.')[1] + '=='))
    require(result['access_token'] and info['sub'] and info['iss'] == issuer and info['aud'] == 'admin-cli',
            'application control')
    return digest(canonical([expected, names, issuer, info['sub']]))


def verify_alerts(export, notices, start, actor, writes, *, opening=False):
    """Match notices by event identity, including distinct events in the same millisecond."""
    realm, client = export['realmId'], export['recoveryClientUuid']
    expected = []
    for stream in ('events', 'adminEvents'):
        for event in export[stream]:
            if stream == 'events':
                kind = event['type']
                require(kind in ('CLIENT_LOGIN', 'CLIENT_LOGIN_ERROR') and event['clientId'] == RECOVERY
                        and (kind == 'CLIENT_LOGIN_ERROR') == ('error' in event), 'recovery login')
            else:
                auth = event['authDetails']
                require(auth['realmId'] == realm and auth['clientId'] == client and auth['userId'] == actor
                        and 'error' not in event, 'recovery actor')
                kind = 'ADMIN_EVENT'
            require(event['realmId'] == realm and event['time'] >= start, 'audit window')
            expected.append((kind, event['time'], digest(canonical([realm, stream, event['id']]))))
    kinds = [k for k, _, _ in expected]
    require(kinds.count('CLIENT_LOGIN') == (2 if opening else 5)
            and kinds.count('CLIENT_LOGIN_ERROR') == (2 if opening else 4), 'login coverage')
    actions = [(x['operationType'], x['resourceType'], x.get('resourcePath') or '') for x in export['adminEvents']]
    require(sorted(actions) == sorted(writes), 'action coverage')
    unseal = one(n for n in notices if n['type'] == 'CUSTODY_UNSEAL')
    require(start <= unseal['eventTimeMs'] <= min(t for _, t, _ in expected), 'unseal order')
    observed = [(n['type'], n['eventTimeMs'], n['reference']) for n in notices if n is not unseal]
    require(sorted(expected) == sorted(observed) and len({ref for _, _, ref in expected}) == len(expected),
            'alert attribution')
    require(all(n['clientId'] == RECOVERY and 0 <= n['receivedTimeMs'] - n['eventTimeMs'] <= 60_000
                for n in notices), 'alert latency')


class Recovery:
    """Only client credentials go into this loopback path. No human or setup login."""
    def __init__(self, send, root, client, secret, realm, actor, run):
        self.send, self.root, self.client, self.secret = send, root, client, secret
        self.realm, self.actor, self.run = realm, actor, run
        self.path = '/clients/' + client
        self.partial = None

    def open(self, phase):
        self.start = now()
        self.timeline = None
        self.partial = dict(phase=phase, startMs=self.start, step='unseal', auditAvailable=False)
        self.outbox = self.root / phase
        self.outbox.mkdir(mode=0o700)
        poll(None, self.outbox)
        notice = json.loads(one(self.outbox.glob('*.json')).read_bytes())
        self.partial.update(notices=[notice], step='service login')
        require(notice['type'] == 'CUSTODY_UNSEAL' and notice['clientId'] == RECOVERY
                and self.start <= notice['eventTimeMs'] <= notice['receivedTimeMs'] <= now()
                and notice['receivedTimeMs'] - notice['eventTimeMs'] <= 60_000, 'missing unseal')
        self.nodes = [API(self.send, i, RECOVERY, self.secret) for i in NODES]
        for api in self.nodes:
            api.grant(dict(client_id=RECOVERY, client_secret=secrets.token_hex(32),
                           grant_type='client_credentials'), 401)
            require(api.call()['id'] == self.realm, 'recovery realm')
            client = api.client(RECOVERY)
            require(client['id'] == self.client and client['serviceAccountsEnabled'] is True
                    and client['standardFlowEnabled'] is False and client['directAccessGrantsEnabled'] is False,
                    'recovery client')
            roles = api.call('/users/' + self.actor + '/role-mappings/realm/composite')
            require(any(r['name'] == 'admin' for r in roles), 'fixture admin')
            require(not api.call('/users/' + self.actor + '/sessions'), 'unexpected recovery session')
        export, notices = self.observe(events(self.nodes[0]))
        verify_alerts(export, notices, self.start, self.actor, [], opening=True)
        self.partial['step'] = 'restoration checks'
        return self.nodes

    def withdraw(self, tokens):
        # Keycloak compares iat and client notBefore at whole-second precision.
        time.sleep(1.05)
        for api in tokens:
            require(api.call()['id'] == self.realm, 'inactive before withdrawal')
        cutoff = now() // 1000
        tokens[-1].put(self.path, dict(notBefore=cutoff))
        checks = []
        for api in tokens:
            statuses = [self.send(i, dict(method='GET', path=MASTER, token=api.token))[0] for i in NODES]
            require(statuses == [401, 401], 'token withdrawal')
            checks.append(statuses)
        return dict(cutoff=cutoff, denied=checks)

    def close(self, export_events, writes):
        self.observe(events(self.nodes[0]))
        self.partial['step'] = 'initial withdrawal'
        initial = self.withdraw(self.nodes)
        self.partial.update(initialWithdrawal=initial, step='rotation')
        rotation = API(self.send, 0, RECOVERY, self.secret)
        replacement = rotation.post(self.path + '/client-secret', {}, 200)['value']
        rotated = now()
        require(replacement and replacement != self.secret, 'rotation')
        self.partial.update(rotationMs=rotated, step='replacement verification')
        probes = []
        for i in NODES:
            self.nodes[i].grant(dict(client_id=RECOVERY, client_secret=self.secret, grant_type='client_credentials'), 401)
            fresh = API(self.send, i, RECOVERY, replacement)
            require(fresh.call()['id'] == self.realm, 'replacement')
            probes.append(fresh)
        self.partial.update(oldSecret=[401, 401], newSecret=[200, 200], step='final withdrawal')
        final = self.withdraw([rotation, *probes])
        self.partial.update(finalWithdrawal=final, step='audit and alerts')
        self.secret = replacement
        export, notices = self.observe(export_events())
        target = self.path[1:]
        verify_alerts(export, notices, self.start, self.actor, writes + [
            ('UPDATE', 'CLIENT', target), ('ACTION', 'CLIENT', target + '/client-secret'),
            ('UPDATE', 'CLIENT', target)])
        audit = self.partial['audit']
        self.partial = None
        return dict(startMs=self.start, fixtureRole='master admin', simulatedUnseal=True,
                    simulatedResealMs=now(), delivery='private local outbox', notices=notices,
                    initialWithdrawal=initial, finalWithdrawal=final, rotationMs=rotated,
                    wrongSecret=[401, 401], oldSecret=[401, 401], newSecret=[200, 200],
                    audit=audit)

    def observe(self, streams):
        users, admins = streams
        self.timeline = native_evidence(self.run, users, admins)
        users = [x for x in users if x['time'] >= self.start and x.get('clientId') == RECOVERY]
        admins = [x for x in admins if x['time'] >= self.start and x['authDetails']['clientId'] == self.client]
        # Never spool native representations (the rotation response can contain a secret).
        export = dict(realm='master', realmId=self.realm, recoveryClientUuid=self.client,
                      events=[{k: x[k] for k in ('id', 'realmId', 'time', 'type', 'clientId', 'error') if k in x}
                              for x in users],
                      adminEvents=[{k: v for k, v in x.items() if k != 'representation'} for x in admins])
        audit = native_evidence(self.run, users, admins)
        for stream, rows in (('events', 'users'), ('adminEvents', 'admin')):
            for event, projection in zip(export[stream], audit[rows], strict=True):
                projection['noticeRef'] = digest(canonical([self.realm, stream, event['id']]))
        self.partial.update(audit=audit, auditAvailable=True)
        source = self.outbox.with_suffix('.' + secrets.token_hex(4) + '.json')
        write_new(source, canonical(export))
        poll(source, self.outbox)
        notices = [json.loads(p.read_bytes()) for p in self.outbox.glob('*.json')]
        self.partial['notices'] = notices
        return export, notices


def check_fault(nodes, frozen, rp):
    observed = [baseline_digest(node, repair_rp=rp) for node in nodes]
    agree(observed)
    if observed != frozen:
        raise Stop('drift')


def baseline_digest(api, *, repair_rp=None):
    realm = api.call()
    if repair_rp is not None:
        require(realm['webAuthnPolicyRpId'] == 'unrelated.lan.test', 'missing lockout')
        realm['webAuthnPolicyRpId'] = repair_rp
    clients = sorted((c['id'], c['directAccessGrantsEnabled'], c.get('authenticationFlowBindingOverrides'))
                     for c in api.call('/clients?max=500'))
    require(0 < len(clients) < 500, 'client inventory')
    aliases = ('browser', 'direct grant', realm['browserFlow'], realm['directGrantFlow'])
    executions = {alias: api.flow(alias) for alias in sorted(set(aliases))}
    return digest(canonical([realm, clients, executions]))


def original_state(api, original, baseline, cli):
    realm = api.call()
    require(all(realm[k] == v for k, v in baseline.items())
            and [api.flow(k) for k in ('browser', 'direct grant')] == original, 'original drift')
    clients = api.call('/clients?max=500')
    require(0 < len(clients) < 500 and not any(c.get('authenticationFlowBindingOverrides') for c in clients)
            and [c['id'] for c in clients if c['directAccessGrantsEnabled']] == [cli], 'grant drift')
    return baseline_digest(api)


def confirm_rebind(api, start, client, payload, run):
    _, admins = events(api)
    change = one(x for x in admins if x['time'] >= start and x['resourceType'] == 'REALM'
                 and x['operationType'] == 'UPDATE')
    require(change['authDetails']['clientId'] == client and 'error' not in change
            and json.loads(change['representation']) == payload, 'rebind audit')
    return native_evidence(run, [], [change])['admin'][0]


def verify_cleanup_inputs(report):
    require(type(report.get('cancelMs')) is int and report['cancelMs'] > report['readyMs']
            and len(report['denials']) == 2 and all(
                row['grant'] == 400 and row['error'] == 'unauthorized_client' and row['anonymous'] == 401
                and len(row['crossRealm']) == 2 and all(x in (401, 403) for x in row['crossRealm'])
                for row in report['denials']), 'denial evidence')
    reader = report['reader']
    require(reader['master'] == [403, 403] and reader['realms'] == 403 and reader['deleted'] == 404
            and reader['effectiveRealmRoles'] == [] and reader['clientMappings'] == [], 'reader evidence')


def verify_recovery(report):
    """Refuse a rebind without complete, timed, post-cleanup proof."""
    from mfa_scenario import verify_complete, verify_sign_in
    verify_complete(report)
    late = report['late']
    login = late['signIn']['login']
    signins = report['signIns'] + [report['postRemoval']]
    require(login['credential'] == signins[0]['login']['credential'] and login['uv'] is True
            and login['sessionRef'] not in {s['login']['sessionRef'] for s in signins}, 'reused session')
    require(report['missingAuditStop'] is True and report['preflight']['simulatedResealMs'] <= report['preparationMs']
            <= report['canary']['timeMs'] < report['trialBinding']['boundMs']
            and report['canary']['uv'] is True, 'switch order')
    require(report['postRemoval']['recordD']['reads'][-1]['endMs'] < late['detectedMs']
            <= late['recovery']['startMs'] <= late['rebind']['timeMs'] <= late['readyMs']
            < login['timeMs'] < late['confirmedMs']
            and 0 < late['confirmedMs'] - late['detectedMs'] <= late['rollbackMs'] < LIMIT_MS, 'late clock')
    require(late['target'] == report['policySha256'] and late['before'] == late['after']
            and len(late['before']) == 2 and len(set(late['before'])) == 1
            and late['controls'] == report['controls'], 'restoration drift')
    binding = dict(readyMs=late['readyMs'], run=report['run'], routes=report['routes'],
                   policySha256=digest(canonical([report['snapshot'], late['rebind']])))
    verify_sign_in(late['signIn'], binding)
    require([d['replica'] for d in late['denials']] == [0, 1] and all(
        d['grant'] == 400 and d['remainingOtp'] == 0
        and late['signIn']['recordD']['reads'][-1]['endMs'] <= d['cancelMs'] <= late['confirmedMs']
        for d in late['denials']), 'late denials')
    for phase in (report['preflight'], report['recovery'], late['recovery']):
        require(phase['initialWithdrawal']['denied'] == [[401, 401]] * 2
                and phase['finalWithdrawal']['denied'] == [[401, 401]] * 3
                and phase['oldSecret'] == phase['wrongSecret'] == [401, 401]
                and phase['newSecret'] == [200, 200]
                and phase['initialWithdrawal']['cutoff'] * 1000 <= phase['rotationMs']
                < phase['finalWithdrawal']['cutoff'] * 1000 <= phase['simulatedResealMs'], 'custody evidence')

