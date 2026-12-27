"""Assertions for the fixed disposable Keycloak 26.7.4 fixture only."""
import hashlib
import hmac
import json
import secrets
import time

from prepare import canonical, digest, require

MASTER = '/admin/realms/master'
ORIGIN = 'https://admin.lan.test'
BROWSER = 'browser-admin-webauthn'
DENY = 'direct-grant-admin-disabled'
CONSOLE = 'security-admin-console'
RECOVERY = 'hexalith-recovery'
POLICY = {
    'webAuthnPolicyRpEntityName': 'Hexalith Keycloak Master Admin',
    'webAuthnPolicyRpId': 'admin.lan.test',
    'webAuthnPolicySignatureAlgorithms': ['ES256'],
    'webAuthnPolicyUserVerificationRequirement': 'required',
    'webAuthnPolicyAuthenticatorAttachment': 'cross-platform',
    'webAuthnPolicyAvoidSameAuthenticatorRegister': True,
    'webAuthnPolicyCreateTimeout': 60,
    'webAuthnPolicyRequireResidentKey': 'Yes',
    'webAuthnPolicyAttestationConveyancePreference': 'none',
}
EVENTS = ['LOGIN', 'LOGIN_ERROR', 'CODE_TO_TOKEN', 'CLIENT_LOGIN', 'CLIENT_LOGIN_ERROR',
          'UPDATE_CREDENTIAL', 'REMOVE_CREDENTIAL', 'LOGOUT', 'REGISTER', 'UPDATE_TOTP']


def one(items):
    item, = items
    return item


class API:
    def __init__(self, send, replica, client, secret):
        self.send, self.replica = send, replica
        self.token = self.grant({'grant_type': 'client_credentials', 'client_id': client,
                                 'client_secret': secret})['access_token']

    def grant(self, form, expected=200, realm='master'):
        status, result = self.send(self.replica, dict(method='POST', form=form,
                                  path=f'/realms/{realm}/protocol/openid-connect/token'))
        require(status == expected and (status == 200 or 'access_token' not in result), 'grant response')
        return result

    def call(self, path='', method='GET', body=None, expected=200, base=MASTER):
        status, result = self.send(self.replica, dict(method=method, path=base + path, token=self.token, body=body))
        require(status == expected, 'REST response')
        return result

    def put(self, path, body):
        self.call(path, 'PUT', body, 204)

    def post(self, path, body, expected=201):
        return self.call(path, 'POST', body, expected)

    def client(self, name):
        return one(self.call('/clients?clientId=' + name))

    def flow(self, name):
        return self.call('/authentication/flows/' + name.replace(' ', '%20') + '/executions')


def create_person(api, name, admin=False):
    password, seed = secrets.token_hex(24), secrets.token_hex(16)
    credentials = [dict(type='password', value=password, temporary=False)]
    if admin:
        credentials.append(dict(type='otp', userLabel='fixture', secretData=json.dumps(dict(value=seed)),
                                credentialData=json.dumps(dict(subType='totp', digits=6, period=30,
                                                              counter=0, algorithm='HmacSHA1'))))
    api.post('/users', dict(username=name, enabled=True, firstName='Lab', lastName='User',
                            email=name + '@example.test', emailVerified=True, credentials=credentials))
    user = one(api.call('/users?username=' + name + '&exact=true'))['id']
    if admin:
        api.post('/users/' + user + '/role-mappings/realm', [api.call('/roles/admin')], 204)
    return dict(username=name, password=password, id=user, seed=seed if admin else None)


def password_form(person):
    counter = int(time.time() // 30).to_bytes(8, 'big')
    mac = hmac.new(person['seed'].encode(), counter, hashlib.sha1).digest()
    offset = mac[-1] & 15
    value = int.from_bytes(mac[offset:offset+4], 'big') & 0x7fffffff
    return dict(grant_type='password', client_id='admin-cli', username=person['username'],
                password=person['password'], totp=f'{value % 1000000:06d}')

def verify_flows(browser, direct):
    def structure(flow):
        return [(step['level'], step.get('providerId', step['displayName']), step['requirement'])
                for step in flow]
    require(structure(browser) == [
        (0, 'auth-cookie', 'ALTERNATIVE'), (0, 'auth-spnego', 'DISABLED'),
        (0, 'identity-provider-redirector', 'DISABLED'), (0, BROWSER + ' forms', 'ALTERNATIVE'),
        (1, 'auth-username-password-form', 'REQUIRED'), (1, 'webauthn-authenticator', 'REQUIRED'),
        (1, 'auth-otp-form', 'DISABLED')], 'unexpected authentication branch')
    require(structure(direct) == [(0, 'deny-access-authenticator', 'REQUIRED')], 'direct grant flow')


def configure(api):
    flows = '/authentication/flows/'
    executions = '/authentication/executions/'
    api.post(flows + 'browser/copy', dict(newName=BROWSER))
    browser = api.flow(BROWSER)
    api.put(flows + BROWSER + '/executions', dict(browser[2], requirement='DISABLED'))
    api.call(executions + browser[5]['id'], 'DELETE', expected=204)
    for provider in ('webauthn-authenticator', 'auth-otp-form'):
        api.post(flows + BROWSER + '%20forms/executions/execution', dict(provider=provider))
    api.post('/authentication/flows', dict(alias=DENY, providerId='basic-flow', topLevel=True, builtIn=False))
    api.post(flows + DENY + '/executions/execution', dict(provider='deny-access-authenticator'))
    for alias, step in [(BROWSER, api.flow(BROWSER)[5]), (DENY, one(api.flow(DENY)))]:
        api.put(flows + alias + '/executions', dict(step, requirement='REQUIRED'))
    browser = api.flow(BROWSER)
    verify_flows(browser, api.flow(DENY))
    for step, value in zip(browser[4:6], ('pwd', 'webauthn'), strict=True):
        api.post(executions + step['id'] + '/config',
                 dict(alias='lab-' + value, config={'default.reference.value': value, 'default.reference.maxAge': '120'}))
    mappers = api.call('/serverinfo', base='/admin')['protocolMapperTypes']['openid-connect']
    require(any(m['id'] == 'oidc-amr-mapper' for m in mappers), 'AMR mapper missing')
    api.post('/clients/' + api.client(CONSOLE)['id'] + '/protocol-mappers/models',
             dict(name='lab-amr', protocol='openid-connect', protocolMapper='oidc-amr-mapper',
                  config={'id.token.claim': 'true', 'access.token.claim': 'true', 'lightweight.claim': 'true'}))
    action = '/authentication/required-actions/webauthn-register'
    api.put(action, dict(api.call(action), enabled=True, defaultAction=False))


def now():
    return time.time_ns() // 1000000


def ceremony(browse, user, mode, key='primary'):
    otp = None
    if mode in ('enroll', 'baseline') and user['seed']:
        # Keycloak refuses reuse within a TOTP time step.
        while int(time.time() // 30) <= user.get('lastStep', 0):
            time.sleep(0.5)
        user['lastStep'] = int(time.time() // 30)
        otp = password_form(user)['totp']
    result = browse(dict(mode=mode, key=key, username=user['username'], password=user['password'], totp=otp))
    if 'failed' in result:
        print('Browser stopped at', result['failed'], flush=True)
        raise ValueError('browser')
    if mode in ('cancel', 'locked'):
        require(result == {'prompt': True}, 'missing WebAuthn challenge')
        return
    require(result['user'] == user['id'] and result['session'], 'wrong principal')
    if mode != 'canary':
        require(result['status'] == (403 if key == 'reader' else 200), 'admin access')
    if mode in ('reader', 'login'):
        for claim in ('amr', 'idAmr'):
            require(sorted(result[claim]) == ['pwd', 'webauthn'], 'AMR')
    return result


def events(api):
    return api.call('/events?max=500'), api.call('/admin-events?max=500')


def audit_login(events, admin, user, session, realm, client, bound, enrolled, read_window):
    login = one(x for x in events if x['type'] == 'LOGIN' and x.get('sessionId') == session)
    details = login['details']
    require(login['realmId'] == realm and login['userId'] == user and login['clientId'] == CONSOLE
            and login['time'] > bound and login['ipAddress'] and details['auth_type'] == 'code'
            and details['auth_method'] == 'openid-connect' and details['credential_type'] == 'webauthn'
            and details['web_authn_authenticator_user_verification_checked'] == 'true'
            and details['public_key_credential_id'] in enrolled
            and details['redirect_uri'] == ORIGIN + '/admin/master/console/', 'LOGIN correlation')
    exchange = one(x for x in events if x['type'] == 'CODE_TO_TOKEN' and x.get('sessionId') == session)
    require(exchange['details']['code_id'] == details['code_id'] and exchange['clientId'] == CONSOLE
            and exchange['time'] >= login['time'] and exchange['userId'] == user and exchange['realmId'] == realm, 'code exchange')
    actions = [x for x in admin if x['time'] >= exchange['time'] and x['realmId'] == realm
               and x['authDetails']['realmId'] == realm and x['authDetails']['clientId'] == client
               and x['authDetails']['userId'] == user and x['resourceType'] == 'REALM']
    update = one(x for x in actions if x['operationType'] == 'UPDATE' and 'error' not in x
                 and json.loads(x['representation']) == {'browserFlow': BROWSER})
    reads = [x for x in actions if x['operationType'] == 'READ' and 'error' not in x
             and x.get('resourcePath') in ('realms/master', 'master')
             and x['authDetails'].get('sessionId') == session
             and read_window[0] <= x['time'] <= read_window[1]]
    return dict(loginMs=login['time'], exchangeMs=exchange['time'], updateMs=update['time'],
                loginFields=sorted(login), detailFields=sorted(details), adminFields=sorted(update),
                actorFields=sorted(update['authDetails']), readEvent=bool(reads),
                readsSha256=digest(canonical(reads)) if reads else None, readWindowMs=read_window,
                amr=['pwd', 'webauthn'], uv=True, credential=digest(details['public_key_credential_id'].encode()),
                correlation=digest(canonical([login, exchange, update])))


def denied(api, browse, user, mode):
    path = '/users/' + user['id'] + '/sessions'
    before = {s['id'] for s in api.call(path)}
    start = now()
    ceremony(browse, user, mode)
    failure = one(x for x in api.call('/events?type=LOGIN_ERROR') if x['time'] >= start
                  and x['clientId'] == CONSOLE and x['error'] == 'not_allowed'
                  and 'web_authn_authentication_error' in x['details'])
    require({s['id'] for s in api.call(path)} <= before, 'unexpected session')
    return failure['time']


def setup_recovery(api):
    secret = secrets.token_hex(32)
    api.post('/clients', dict(clientId=RECOVERY, secret=secret, publicClient=False,
                              standardFlowEnabled=False, directAccessGrantsEnabled=False, serviceAccountsEnabled=True))
    client = api.client(RECOVERY)['id']
    actor = api.call('/clients/' + client + '/service-account-user')['id']
    api.post('/users/' + actor + '/role-mappings/realm', [api.call('/roles/admin')], 204)
    return client, secret


def cross_realm(api):
    base = '/admin/realms/fixture-other'
    api.call('', 'POST', dict(realm='fixture-other', enabled=True), 201, '/admin/realms')
    password = secrets.token_hex(24)
    api.call('/users', 'POST', dict(username='other', enabled=True, firstName='Lab', lastName='Other',
             email='other@example.test', credentials=[dict(type='password', value=password, temporary=False)]),
             201, base)
    return password, digest(canonical(api.call(base=base)))


def negative_api(api, user, other):
    realm = api.call()
    require(realm['browserFlow'] == BROWSER and realm['directGrantFlow'] == DENY
            and all(realm[k] == v for k, v in POLICY.items()) and not realm['webAuthnPolicyExtraOrigins'],
            'realm drift')
    verify_flows(api.flow(BROWSER), api.flow(DENY))
    require(all(c['directAccessGrantsEnabled'] is False for c in api.call('/clients')), 'client grants')
    error = api.grant(password_form(user), 400)['error']
    require(error == 'unauthorized_client', 'grant denial')
    other_token = api.grant(dict(client_id='admin-cli', grant_type='password', username='other',
                                 password=other), realm='fixture-other')['access_token']
    statuses = []
    for path in ('/admin/realms', MASTER):
        anonymous, _ = api.send(api.replica, dict(method='GET', path=path))
        status, _ = api.send(api.replica, dict(method='GET', path=path, token=other_token))
        require(anonymous == 401 and status in (401, 403), 'realm denial')
        statuses.append(status)
    return dict(grant=400, error=error, anonymous=401, crossRealm=statuses)


def recover(send, browse, user, root, client, secret, baseline, original, other_digest):
    from recovery_watcher import poll
    from prepare import write_new

    outbox = root / 'notices'
    outbox.mkdir(mode=0o700)
    poll(None, outbox)
    start = now()
    recovery = API(send, 0, RECOVERY, secret)
    recovery.grant(dict(client_id=RECOVERY, client_secret=secrets.token_hex(32), grant_type='client_credentials'), 401)
    require(recovery.call()['browserFlow'] == BROWSER, 'missing lockout')
    require(recovery.call()['webAuthnPolicyRpId'] == 'unrelated.lan.test', 'broken RP not observed')
    recovery.put('', baseline)
    recovery.put('/clients/' + recovery.client('admin-cli')['id'], dict(directAccessGrantsEnabled=True))
    for replica in range(2):
        recovery.replica = replica
        realm = recovery.call()
        require(all(realm[k] == v for k, v in baseline.items()) and recovery.client('admin-cli')['directAccessGrantsEnabled']
                and [recovery.flow(k) for k in baseline.values()] == original
                and recovery.flow(BROWSER) and digest(canonical(recovery.call(base='/admin/realms/fixture-other'))) == other_digest,
                'rollback drift')
    ceremony(browse, user, 'baseline')
    elapsed = now() - start
    require(elapsed < 300000, 'Tier 1 timeout')
    replacement = recovery.post('/clients/' + client + '/client-secret', {}, 200)['value']
    require(replacement and replacement != secret, 'rotation')
    for replica in range(2):
        recovery.replica = replica
        recovery.grant(dict(client_id=RECOVERY, client_secret=secret, grant_type='client_credentials'), 401)
        rotated = API(send, replica, RECOVERY, replacement)
        require(rotated.call()['browserFlow'] == baseline['browserFlow'], 'rotated client')
    users, admins = events(rotated)
    updates = [x for x in admins if x['authDetails']['clientId'] == client and x['time'] >= start
               and x['operationType'] == 'UPDATE' and x['resourceType'] == 'REALM']
    require(json.loads(one(updates)['representation']) == baseline, 'recovery audit')
    export = root / 'events.json'
    write_new(export, canonical(dict(realm='master', realmId=realm['id'], recoveryClientUuid=client,
                                     events=users, adminEvents=admins)))
    poll(export, outbox)
    notices = [json.loads(p.read_bytes()) for p in outbox.glob('*.json')]
    kinds = [notice['type'] for notice in notices]
    require(kinds.count('CLIENT_LOGIN') == 3 and kinds.count('CLIENT_LOGIN_ERROR') == 3
            and kinds.count('ADMIN_EVENT') >= 3 and kinds.count('CUSTODY_UNSEAL') == 1, 'alert coverage')
    require(all(0 <= n['receivedTimeMs'] - n['eventTimeMs'] <= 60000 for n in notices), 'alert latency')
    return dict(rollbackMs=elapsed, oldSecret=[401, 401], newSecret=[200, 200], wrongSecret=401,
                delivery='private local outbox', simulatedUnseal=True, notices=notices)


def rehearse(send, browse, bootstrap, root):
    def setup(i=0):
        return API(send, i, 'lab-setup', bootstrap)

    report = dict(gaps=[], policy=POLICY, authenticator='virtual CTAP2 USB', aal='unclassified')
    for replica in range(2):
        require(send(replica, dict(method='probe', path='/')) == [0, 'refused'], 'HTTP open')
    api = setup()
    api.put('/events/config', dict(eventsEnabled=True, adminEventsEnabled=True, adminEventsDetailsEnabled=True,
                                   enabledEventTypes=EVENTS, eventsExpiration=86400))
    api.put('', dict(attributes={'frontendUrl': ORIGIN}, sslRequired='all', **POLICY))
    api = setup()
    realm = api.call()
    config = api.call('/events/config')
    require(config['adminEventsEnabled'] and config['adminEventsDetailsEnabled'] and config['eventsEnabled']
            and set(EVENTS) <= set(config['enabledEventTypes']), 'audit settings')
    require(realm['sslRequired'] == 'all' and realm['attributes']['frontendUrl'] == ORIGIN, 'origin')
    report['loopback'] = dict(https8443='verified backend CA and DNS SAN', http8080='refused', replicas=2)
    baseline = dict(browserFlow='browser', directGrantFlow='direct grant')
    require(all(realm[k] == v for k, v in baseline.items()) and api.client('admin-cli')['directAccessGrantsEnabled'],
            'baseline')
    original = [api.flow(k) for k in baseline.values()]
    client, secret = setup_recovery(api)
    other, other_digest = cross_realm(api)
    user = create_person(api, 'operator', True)
    reader = create_person(api, 'reader')
    user['lastStep'] = int(time.time() // 30)
    require(api.grant(password_form(user))['access_token'], 'positive control')
    print('Baseline password + TOTP accepted. Preparing flows and virtual keys.', flush=True)
    configure(api)
    reader_path = '/users/' + reader['id']
    roles = reader_path + '/role-mappings/realm'
    api.call(roles, 'DELETE', api.call(roles), 204)
    require(not api.call(roles + '/composite') and not api.call(reader_path + '/role-mappings').get('clientMappings'),
            'reader privileges')
    for person, key in [(reader, 'reader'), (user, 'primary'), (user, 'backup')]:
        api = setup()
        api.put('/users/' + person['id'], dict(requiredActions=['webauthn-register']))
        ceremony(browse, person, 'enroll', key)
        print('Enrolled', key, flush=True)
    api = setup()
    credentials = api.call('/users/' + user['id'] + '/credentials')
    require(len([c for c in credentials if c['type'] == 'webauthn' and c['id'] and c['createdDate']]) == 2
            and any(c['type'] == 'otp' for c in credentials), 'credential inventory')
    account = api.client('account-console')
    require(account['enabled'] and not account.get('authenticationFlowBindingOverrides'), 'canary')
    flow_id = one(f for f in api.call('/authentication/flows') if f['alias'] == BROWSER)['id']
    api.put('/clients/' + account['id'], dict(authenticationFlowBindingOverrides={'browser': flow_id}))
    canary = ceremony(browse, user, 'canary')
    require(api.call()['browserFlow'] == 'browser' and any(x.get('sessionId') == canary['session']
            and x['clientId'] == 'account-console' for x in api.call('/events?type=LOGIN')), 'canary login')
    api.put('/clients/' + account['id'], dict(authenticationFlowBindingOverrides={}))
    cli = api.client('admin-cli')['id']
    api.put('/clients/' + cli, dict(directAccessGrantsEnabled=False))
    binding = dict(browserFlow=BROWSER, directGrantFlow=DENY)
    api.put('', binding)
    users, admins = events(api)
    bound = one(x for x in admins if x['resourceType'] == 'REALM' and x['operationType'] == 'UPDATE'
                and json.loads(x['representation']) == binding)
    disabled = one(x for x in admins if x.get('resourcePath') == 'clients/' + cli
                   and json.loads(x['representation']) == {'directAccessGrantsEnabled': False})
    enrolled = {x['details']['public_key_credential_id'] for x in users if x['type'] == 'UPDATE_CREDENTIAL'
                and x['userId'] == user['id'] and x['time'] <= bound['time']
                and x['details']['credential_type'] == 'webauthn'}
    require(len(enrolled) == 2 and disabled['time'] <= bound['time'], 'binding audit')
    report['enrollments'] = [dict(timeMs=x['time'], sha256=digest(canonical(x))) for x in users
                             if x['type'] == 'UPDATE_CREDENTIAL' and x['userId'] == user['id']
                             and x['details']['credential_type'] == 'webauthn']
    report.update(binding=binding, bindingMs=bound['time'], enrollmentCount=len(enrolled),
                  flows=[api.flow(BROWSER), api.flow(DENY)], bindingDigest=digest(canonical([bound, disabled])))
    report['flowSha256'] = digest(canonical(report['flows']))
    console = api.client(CONSOLE)['id']
    report['signIns'] = []
    for key in ('primary', 'backup'):
        result = ceremony(browse, user, 'login', key)
        require(result['update'] == 204, 'audited no-change write')
        report['signIns'].append(audit_login(*events(api), user['id'], result['session'], realm['id'], console,
                                              bound['time'], enrolled, result['readWindow']))
        report['signIns'][-1]['replicas'] = result['replicas']
    require(len({x['credential'] for x in report['signIns']}) == 2, 'distinct keys')
    if not all(x['readEvent'] for x in report['signIns']):
        report['gaps'].append('Record D: no native READ event for authenticated GET. Separate UPDATE witnessed.')
    print('Fresh UV, AMR and same-session audit checks complete.', flush=True)
    report['cancelMs'] = denied(api, browse, user, 'cancel')
    while int(time.time() // 30) <= user['lastStep']:
        time.sleep(0.5)
    report['denials'] = [negative_api(setup(i), user, other) for i in range(2)]
    api = setup()
    result = ceremony(browse, reader, 'reader', 'reader')
    require(result['list'] == 403, 'reader realm list')
    api.call(reader_path, 'DELETE', expected=204)
    api.call(reader_path, expected=404)
    report['reader'] = dict(master=result['replicas'], realms=403, deleted=404)
    print('Denials verified. Simulating broken RP binding.', flush=True)
    api.put('', dict(POLICY, webAuthnPolicyRpId='unrelated.lan.test'))
    require(api.call()['webAuthnPolicyRpId'] == 'unrelated.lan.test', 'lockout not applied')
    report['lockoutMs'] = denied(api, browse, user, 'locked')
    report['recovery'] = recover(send, browse, user, root, client, secret, baseline, original, other_digest)
    # Independent happy-path exercise after proving rollback with the original TOTP intact.
    print('Tier 1 and rotation verified. Testing session and OTP cleanup.', flush=True)
    api = setup()
    api.put('/clients/' + cli, dict(directAccessGrantsEnabled=False))
    api.put('', {**binding, **POLICY})
    path = '/users/' + user['id']
    require(api.call(path + '/sessions'), 'missing pre-change sessions')
    api.post(path + '/logout', {}, 204)
    require(not api.call(path + '/sessions'), 'pre-change sessions remain')
    otp = one(c for c in credentials if c['type'] == 'otp')
    api.call(path + '/credentials/' + otp['id'], 'DELETE', expected=204)
    require(not any(c['type'] == 'otp' for c in api.call(path + '/credentials')), 'OTP remains')
    result = ceremony(browse, user, 'login')
    require(result['update'] == 204, 'post-removal update')
    report['postRemoval'] = audit_login(*events(api), user['id'], result['session'], realm['id'], console,
                                        bound['time'], enrolled, result['readWindow'])
    report['postRemoval']['replicas'] = result['replicas']
    report['publicFixture'] = 'ping and private path closures before and after'
    return report
