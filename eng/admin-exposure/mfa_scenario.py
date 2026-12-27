"""Assertions for the fixed disposable Keycloak 26.7.4 fixture only."""
import base64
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
    references = []
    for step, value in zip(browser[4:6], ('pwd', 'webauthn'), strict=True):
        body = dict(alias='lab-' + value, config={'default.reference.value': value, 'default.reference.maxAge': '120'})
        api.post(executions + step['id'] + '/config', body)
        references.append(dict(execution=step['id'], submitted=body, sha256=digest(canonical(body))))
    mappers = api.call('/serverinfo', base='/admin')['protocolMapperTypes']['openid-connect']
    require(any(m['id'] == 'oidc-amr-mapper' for m in mappers), 'AMR mapper missing')
    api.post('/clients/' + api.client(CONSOLE)['id'] + '/protocol-mappers/models',
             dict(name='lab-amr', protocol='openid-connect', protocolMapper='oidc-amr-mapper',
                  config={'id.token.claim': 'true', 'access.token.claim': 'true', 'lightweight.claim': 'true'}))
    action = '/authentication/required-actions/webauthn-register'
    api.put(action, dict(api.call(action), enabled=True, defaultAction=False))
    return references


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
    streams = [api.call('/' + name + '?max=500') for name in ('events', 'admin-events')]
    require(all(isinstance(stream, list) and len(stream) < 500 for stream in streams), 'event coverage')
    return streams


def reference(run, *values):
    return digest(canonical([run, *values]))


def verify_reads(reads, admin, binding, session, exchange, expires, finished, correlation):
    require(isinstance(reads, list) and len(reads) == 2, 'missing replica read')
    require(type(expires) is int and len(set(binding['routes'])) == 2, 'read bounds')
    pair = []
    previous = exchange
    for node, read in enumerate(reads):
        start, end = read['startMs'], read['endMs']
        require(type(start) is int and type(end) is int and previous <= start <= end <= finished
                and end < expires, 'read window')
        previous = end
        require(type(read['node']) is int and type(read['served']) is int and read['node'] == read['served'] == node
                and read['tokenMatch'] is True and read['method'] == 'GET' and read['path'] == MASTER
                and type(read['status']) is int and read['status'] == 200, 'read attribution')
        projection = dict(realm='master', realmId=binding['realm'], browserFlow=BROWSER, directGrantFlow=DENY)
        require(all(read[k] == v for k, v in projection.items()), 'read representation')
        pair.append(dict(replica=node, routeRef=binding['routes'][node], startMs=start, endMs=end,
                         method=read['method'], path=read['path'], status=read['status'], tokenMatch=True,
                         realmSha256=digest(canonical(projection))))
    native = []
    for event in admin:
        if event['operationType'] != 'READ' or not exchange <= event['time'] <= finished:
            continue
        actor = event['authDetails']
        require(event['resourceType'] == 'REALM' and 'error' not in event
                and event.get('resourcePath') in ('realms/master', 'master')
                and actor.get('realmId') == event['realmId'] == binding['realm']
                and actor.get('userId') == binding['user'] and actor.get('clientId') == binding['client']
                and actor.get('sessionId') == session
                and any(r['startMs'] <= event['time'] <= r['endMs'] for r in pair), 'conflicting native read')
        native.append(digest(canonical(event)))
    return dict(method='session-bound-get-v1', nativeReadObserved=bool(native), nativeReadRefs=native,
                exchangeRef=correlation, reads=pair,
                readsSha256=reference(binding['run'], binding['policySha256'], correlation, pair))


def audit_login(events, admin, binding, result, credential, finished):
    session, user = result['session'], binding['user']
    require(isinstance(session, str) and session and user == result['user'] and result['uv'] is True,
            'fresh subject')
    for key in ('amr', 'idAmr'):
        require(isinstance(result[key], list) and sorted(result[key]) == ['pwd', 'webauthn'], 'token AMR')
    login = one(x for x in events if x['type'] == 'LOGIN' and x.get('sessionId') == session)
    details = login['details']
    code = details['code_id']
    require(isinstance(code, str) and code and login['ipAddress'] and details['auth_type'] == 'code'
            and details['auth_method'] == 'openid-connect' and details['credential_type'] == 'webauthn'
            and details['web_authn_authenticator_user_verification_checked'] == 'true'
            and details['public_key_credential_id'] == credential
            and details['redirect_uri'] == ORIGIN + '/admin/master/console/', 'LOGIN correlation')
    candidates = [x for x in events if x['type'] in ('LOGIN', 'CODE_TO_TOKEN')
                  and (x.get('sessionId') == session or x.get('details', {}).get('code_id') == code)]
    require(len(candidates) == 2, 'ambiguous event pair')
    exchange = one(x for x in candidates if x['type'] == 'CODE_TO_TOKEN')
    for event in candidates:
        require('error' not in event and event['realmId'] == binding['realm'] and event['userId'] == user
                and event['clientId'] == CONSOLE and event['sessionId'] == session
                and event['details']['code_id'] == code and type(event['time']) is int, 'event actor')
    require(binding['readyMs'] < login['time'] <= exchange['time'], 'stale event')
    if 'token_id' in exchange['details']:
        require(result['tokenId'] and exchange['details']['token_id'] == result['tokenId'], 'token identifier')
    run = binding['run']

    def projection(event):
        return dict(type=event['type'], timeMs=event['time'], client=event['clientId'],
                    realmRef=reference(run, event['realmId']), userRef=reference(run, event['userId']),
                    sessionRef=reference(run, event['sessionId']), codeRef=reference(run, event['details']['code_id']))

    login_proof = dict(projection(login), credential=reference(run, credential), uv=True,
                       redirectRef=reference(run, details['redirect_uri']))
    exchange_proof = dict(projection(exchange), tokenIdChecked='token_id' in exchange['details'])
    correlation = digest(canonical([login_proof, exchange_proof]))
    record = verify_reads(result['reads'], admin, binding, session, exchange['time'], result['expiresMs'],
                          finished, correlation)
    return dict(login=login_proof, exchange=exchange_proof, correlation=correlation,
                amr=result['amr'], idAmr=result['idAmr'], expiresMs=result['expiresMs'],
                policySha256=binding['policySha256'], recordD=record)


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


def audit_settings(api):
    settings = api.call('/events/config')
    require(settings['adminEventsEnabled'] and settings['adminEventsDetailsEnabled'] and settings['eventsEnabled']
            and set(EVENTS) <= set(settings['enabledEventTypes']) and settings['eventsExpiration'] >= 86400,
            'audit settings')
    return settings


def policy_snapshot(api, references):
    realm = api.call()
    require(realm['browserFlow'] == BROWSER and realm['directGrantFlow'] == DENY
            and all(realm[k] == v for k, v in POLICY.items()) and not realm['webAuthnPolicyExtraOrigins']
            and realm['attributes']['frontendUrl'] == ORIGIN and realm['sslRequired'] == 'all', 'realm drift')
    flows = [api.flow(BROWSER), api.flow(DENY)]
    verify_flows(*flows)
    clients = api.call('/clients?max=500')
    require(0 < len(clients) < 500 and all(c['directAccessGrantsEnabled'] is False for c in clients),
            'client grants')
    require(all(not c.get('authenticationFlowBindingOverrides') for c in clients), 'client override')
    console = one(c for c in clients if c['clientId'] == CONSOLE)
    mapper = one(m for m in console['protocolMappers'] if m['protocolMapper'] == 'oidc-amr-mapper')
    require(all(mapper['config'].get(k) == 'true' for k in ('id.token.claim', 'access.token.claim',
                                                           'lightweight.claim')), 'AMR claims')
    # Keycloak masks these values in readback and native events. Check the exact accepted
    # input, bound execution and alias. The pilot also checks actual AMR and caps age at 120 s.
    refs = []
    for step, ref in zip(flows[0][4:6], references, strict=True):
        config = api.call('/authentication/config/' + step['authenticationConfig'])
        require(ref['execution'] == step['id'] and config['id'] == step['authenticationConfig']
                and config['alias'] == ref['submitted']['alias'], 'AMR execution binding')
        values = config['config']
        require(set(values) == set(ref['submitted']['config']) and all(v and not v.strip('*') for v in values.values()),
                'unexpected AMR readback')
        refs.append(dict(ref, id=config['id'], readback='masked'))
    settings = audit_settings(api)
    return dict(realm=realm['id'], client=console['id'], flows=flows, policy=POLICY, mapper=mapper['config'],
                references=refs, audit=sorted(settings['enabledEventTypes']), retention=settings['eventsExpiration'],
                clients=sorted((c['id'], c['clientId'], c['directAccessGrantsEnabled']) for c in clients))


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


def key_bytes(value):
    return base64.b64decode(value + '=' * (-len(value) % 4), altchars=b'-_', validate=True)


def binding_events(admin, realm, actor, cli, binding, since, run):
    changes = [x for x in admin if x['time'] >= since and x['operationType'] == 'UPDATE'
               and x['resourceType'] in ('REALM', 'CLIENT')]
    bound = one(x for x in changes if x['resourceType'] == 'REALM')
    disabled = one(x for x in changes if x.get('resourcePath') == 'clients/' + cli)
    for event in (bound, disabled):
        auth = event['authDetails']
        require('error' not in event and event['realmId'] == auth['realmId'] == realm
                and auth['clientId'] == actor and auth['userId'], 'binding actor')
    require(len(changes) == 2 and disabled['time'] <= bound['time']
            and json.loads(bound['representation']) == binding
            and json.loads(disabled['representation']) == {'directAccessGrantsEnabled': False}, 'binding audit')
    require(bound['authDetails']['userId'] == disabled['authDetails']['userId'], 'binding user')
    projected = native_evidence(run, [], [bound, disabled])['admin']
    return dict(boundMs=bound['time'], disabledMs=disabled['time'], actor=projected[0]['userRef'],
                changes=projected, bindingDigest=digest(canonical(projected)))


def native_evidence(run, users, admins):
    # Keep the full timeline without raw identifiers or representations.
    def ref(value):
        return reference(run, value) if value else None

    user_events = []
    for event in users:
        details = event.get('details', {})
        row = dict(type=event['type'], timeMs=event['time'], success='error' not in event,
                   realmRef=ref(event.get('realmId')), userRef=ref(event.get('userId')),
                   clientRef=ref(event.get('clientId')), sessionRef=ref(event.get('sessionId')),
                   codeRef=ref(details.get('code_id')), credential=ref(details.get('public_key_credential_id')),
                   redirectRef=ref(details.get('redirect_uri')),
                   uv=details.get('web_authn_authenticator_user_verification_checked') == 'true')
        user_events.append(row)
    changes = []
    for event in admins:
        actor = event['authDetails']
        changes.append(dict(type=event['operationType'], resource=event['resourceType'], timeMs=event['time'],
                            success='error' not in event, realmRef=ref(event.get('realmId')),
                            actorRealmRef=ref(actor.get('realmId')), userRef=ref(actor.get('userId')),
                            clientRef=ref(actor.get('clientId')), sessionRef=ref(actor.get('sessionId')),
                            targetRef=ref(event.get('resourcePath') or event.get('realmId')),
                            representationRef=ref(event.get('representation'))))
    return dict(limit=500, userCount=len(users), adminCount=len(admins), users=user_events, admin=changes,
                capturedMs=now())


def confirm_profile(active, sessions):
    require(active and active in {s['id'] for s in sessions}, 'profile A lost')


def verify_sign_in(sign_in, binding):
    pair = sign_in['recordD']
    require(sign_in['policySha256'] == binding['policySha256']
            and sign_in['login']['timeMs'] > binding['readyMs']
            and sign_in['correlation'] == pair['exchangeRef'] == digest(canonical([sign_in['login'], sign_in['exchange']]))
            and pair['readsSha256'] == reference(binding['run'], binding['policySha256'],
                                                 sign_in['correlation'], pair['reads'])
            and [r['replica'] for r in pair['reads']] == [0, 1]
            and [r['routeRef'] for r in pair['reads']] == binding['routes'], 'receipt mismatch')


def verify_pair(sign_ins, binding):
    require(len(sign_ins) == 2 and len({s['login']['credential'] for s in sign_ins}) == 2
            and len({s['login']['sessionRef'] for s in sign_ins}) == 2, 'distinct sign-ins')
    for s in sign_ins:
        verify_sign_in(s, binding)


def verify_complete(report):
    verify_pair(report['signIns'], report)
    repeat = report.get('postRemoval')
    require(isinstance(repeat, dict), 'missing post-removal sign-in')
    verify_sign_in(repeat, report)
    before = [s['login'] for s in report['signIns']]
    cleanup = report['revocation']
    require(cleanup['remainingSessions'] == cleanup['remainingOtp'] == 0
            and all(s['recordD']['reads'][-1]['endMs'] <= cleanup['completedMs'] for s in report['signIns'])
            and cleanup['completedMs'] < repeat['login']['timeMs']
            and repeat['login']['credential'] == before[0]['credential']
            and repeat['login']['sessionRef'] not in {s['sessionRef'] for s in before}, 'post-removal evidence')


def cleanup_credentials(report, api, path, credentials, active, close_profile):
    verify_pair(report['signIns'], report)
    from mfa_recovery import verify_cleanup_inputs
    verify_cleanup_inputs(report)
    confirm_profile(active, api.call(path + '/sessions'))
    report['profileA'] = dict(sessionRef=reference(report['run'], active), checkedMs=now())
    close_profile()
    print('V1–V5 verified. Testing session and OTP cleanup.', flush=True)
    api.post(path + '/logout', {}, 204)
    require(not api.call(path + '/sessions'), 'pre-change sessions remain')
    otp = one(c for c in credentials if c['type'] == 'otp')
    api.call(path + '/credentials/' + otp['id'], 'DELETE', expected=204)
    require(not any(c['type'] == 'otp' for c in api.call(path + '/credentials')), 'OTP remains')
    report['revocation'] = dict(completedMs=now(), remainingSessions=0, remainingOtp=0)


def switch(window, api, actor, cli, realm, payload, run):
    window.check(switch=True)
    audit_settings(api)
    start = now()
    api.put('/clients/' + cli, dict(directAccessGrantsEnabled=False))
    api.put('', payload)
    users, admins = events(api)
    return users, binding_events(admins, realm, actor, cli, payload, start, run)


def missing_binding_stops_cleanup(admins, realm, actor, cli, payload, since, run):
    # Withhold the applicable realm event from a copy only. Preserve the actual timeline.
    missing = [event for event in admins if event['resourceType'] != 'REALM']
    try:
        binding_events(missing, realm, actor, cli, payload, since, run)
    except ValueError:
        return True
    raise ValueError('missing audit accepted')


def rehearse(send, browse, bootstrap, root, routes, close_profile, public):
    from mfa_recovery import Stop, Window
    window = Window(send)
    report = dict(gaps=[], policy=POLICY, authenticator='virtual CTAP2 USB', aal='unclassified',
                  run=secrets.token_hex(16), routes=routes, rule='session-bound-get-v1')
    try:
        exercise(window, browse, bootstrap, root, close_profile, public, report)
    except Exception as error:
        import traceback
        cause = str(error) if isinstance(error, Stop) else 'verification failure'
        report['containment'] = window.hold(cause, public)
        report['gaps'].append(cause)
        service = window.service
        if service and service.partial:
            report['incompleteRecovery'] = service.partial
            if service.timeline:
                report['native'] = service.timeline
        for frame in traceback.extract_tb(error.__traceback__):
            print(frame.name, frame.lineno, flush=True)
    return report


def exercise(window, browse, bootstrap, root, close_profile, public, report):
    import mfa_recovery as recovery
    run, routes = report['run'], report['routes']
    send = window.send

    def setup(i=0):
        return API(send, i, 'lab-setup', bootstrap)

    for replica in range(2):
        require(send(replica, dict(method='probe', path='/')) == [0, 'refused'], 'HTTP open')
    api = setup()
    api.put('/events/config', dict(eventsEnabled=True, adminEventsEnabled=True, adminEventsDetailsEnabled=True,
                                   enabledEventTypes=EVENTS, eventsExpiration=86400))
    # Seed the empty fixture before measuring the pre-change baseline.
    client, secret = setup_recovery(api)
    other, other_digest = cross_realm(api)
    user = create_person(api, 'operator', True)
    reader = create_person(api, 'reader')
    actor_id = api.call('/clients/' + client + '/service-account-user')['id']

    def isolated(replica, request):
        return window(replica, request, isolated=True)

    service = recovery.Recovery(isolated, root, client, secret, api.call()['id'], actor_id, run)
    window.service = service
    del secret
    audit_settings(api)

    def before():
        return [recovery.baseline_digest(setup(i)) for i in range(2)]

    original = [api.flow(k) for k in ('browser', 'direct grant')]
    report['stopCases'] = recovery.stop_cases(before, public)
    send = window
    window.custody = MASTER + service.path
    window.check()
    controls = []
    for node in service.open('preflight'):
        audit_settings(node)
        require(node.call('/authentication/flows') and node.call('/users/' + user['id'])['enabled'],
                'recovery permissions')
        controls.append(recovery.continuity(node, other, other_digest, window))
    require(controls[0] == controls[1], 'control disagreement')
    report['controls'] = controls
    public()
    report['preflight'] = service.close(lambda: events(setup()), [])
    window.custody = None
    window.proven = window.alerts = True
    window.check()
    print('Independent recovery, withdrawal, rotation and alerts verified.', flush=True)
    api = setup()
    report['preparationMs'] = now()
    api.put('', dict(attributes={'frontendUrl': ORIGIN}, sslRequired='all', **POLICY))
    api = setup()
    realm = api.call()
    audit_settings(api)
    require(realm['sslRequired'] == 'all' and realm['attributes']['frontendUrl'] == ORIGIN, 'origin')
    report['loopback'] = dict(https8443='verified backend CA and DNS SAN', http8080='refused', replicas=2)
    baseline = dict(browserFlow='browser', directGrantFlow='direct grant')
    require(all(realm[k] == v for k, v in baseline.items()) and api.client('admin-cli')['directAccessGrantsEnabled'],
            'baseline')
    require(original == [api.flow(k) for k in baseline.values()], 'original baseline drift')
    user['lastStep'] = int(time.time() // 30)
    require(api.grant(password_form(user))['access_token'], 'positive control')
    print('Baseline password + TOTP accepted. Preparing flows and virtual keys.', flush=True)
    references = configure(api)
    reader_path = '/users/' + reader['id']
    roles = reader_path + '/role-mappings/realm'
    api.call(roles, 'DELETE', api.call(roles), 204)
    require(not api.call(roles + '/composite') and not api.call(reader_path + '/role-mappings').get('clientMappings'),
            'reader privileges')
    def enroll(data):
        window.check()
        return browse(data)

    keys = {}
    for person, key in [(reader, 'reader'), (user, 'primary'), (user, 'backup')]:
        api = setup()
        api.put('/users/' + person['id'], dict(requiredActions=['webauthn-register']))
        registration = ceremony(enroll, person, 'enroll', key)
        if person is user:
            keys[key] = key_bytes(registration['assertedKey'])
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
    login = one(x for x in api.call('/events?type=LOGIN') if x.get('sessionId') == canary['session'])
    require(api.call()['browserFlow'] == 'browser' and login['clientId'] == 'account-console'
            and login['userId'] == user['id'] and login['realmId'] == realm['id'] and 'error' not in login
            and login['details']['web_authn_authenticator_user_verification_checked'] == 'true'
            and canary.get('uv') is True and key_bytes(canary['assertedKey']) == keys['primary']
            and key_bytes(login['details']['public_key_credential_id']) == keys['primary'], 'canary login')
    window.uv = True
    report['canary'] = native_evidence(run, [login], [])['users'][0]
    # The client update merges overrides. Explicitly clear the canary binding and read it back.
    api.put('/clients/' + account['id'], dict(authenticationFlowBindingOverrides={'browser': ''}))
    require(not api.client('account-console').get('authenticationFlowBindingOverrides'), 'canary override remains')
    cli = api.client('admin-cli')['id']
    actor = api.client('lab-setup')['id']
    binding = dict(browserFlow=BROWSER, directGrantFlow=DENY)
    prepared = {**baseline, **POLICY}
    before_switch = [recovery.original_state(setup(i), original, prepared, cli) for i in range(2)]

    recovery.agree(before_switch)
    users, report['trialBinding'] = switch(window, api, actor, cli, realm['id'], binding, run)
    registrations = [x for x in users if x['type'] == 'UPDATE_CREDENTIAL' and x['userId'] == user['id']
                     and x['details']['credential_type'] == 'webauthn']
    require(len(registrations) == 2 and all(x['realmId'] == realm['id'] and 'error' not in x
            and x['time'] <= report['trialBinding']['boundMs'] for x in registrations), 'enrollment events')
    enrolled = {key_bytes(x['details']['public_key_credential_id']): x for x in registrations}
    inventory = {key_bytes(json.loads(c['credentialData'])['credentialId']) for c in credentials
                 if c['type'] == 'webauthn'}
    require(len(enrolled) == 2 and set(enrolled) == inventory == set(keys.values()), 'enrollment inventory')
    registrations = native_evidence(run, registrations, [])['users']
    report['enrollments'] = [dict(row, sha256=digest(canonical(row))) for row in registrations]

    # Finish the destructive rollback trial first. V1–V5 must all describe the switch used for cleanup.
    print('Enrollment verified. Simulating broken RP binding.', flush=True)
    trial = [recovery.baseline_digest(setup(i)) for i in range(2)]
    recovery.agree(trial)
    recovery.agree([policy_snapshot(setup(i), references) for i in range(2)])
    api.put('', dict(POLICY, webAuthnPolicyRpId='unrelated.lan.test'))
    require(api.call()['webAuthnPolicyRpId'] == 'unrelated.lan.test', 'lockout not applied')
    report['lockoutMs'] = denied(api, browse, user, 'locked')
    window.start(report['lockoutMs'])
    report['missingAuditStop'] = missing_binding_stops_cleanup(
        events(api)[1], realm['id'], actor, cli, binding, report['trialBinding']['disabledMs'], run)
    require(any(c['type'] == 'otp' for c in api.call('/users/' + user['id'] + '/credentials')), 'early OTP')
    nodes = service.open('early')
    recovery.check_fault(nodes, trial, POLICY['webAuthnPolicyRpId'])
    require([recovery.continuity(node, other, other_digest, window) for node in nodes] == controls, 'early drift')
    nodes[0].put('', prepared)
    nodes[0].put('/clients/' + cli, dict(directAccessGrantsEnabled=True))
    rebind = recovery.confirm_rebind(nodes[0], service.start, client, prepared, run)
    after = [recovery.original_state(node, original, prepared, cli) for node in nodes]
    require(before_switch == after and [recovery.continuity(node, other, other_digest, window) for node in nodes] == controls,
            'rollback drift')
    public()
    active = ceremony(browse, user, 'baseline')['session']
    elapsed = window.finish()
    report['recovery'] = service.close(lambda: events(setup()), [
        ('UPDATE', 'REALM', ''), ('UPDATE', 'CLIENT', 'clients/' + cli)])
    report['recovery'].update(rollbackMs=elapsed, before=before_switch, after=after, rebind=rebind)
    print('Tier 1 and rotation verified. Checking fresh binding.', flush=True)
    api = setup()
    require([recovery.original_state(setup(i), original, prepared, cli) for i in range(2)] == before_switch,
            'pre-switch drift')
    _, report['binding'] = switch(window, api, actor, cli, realm['id'], {**binding, **POLICY}, run)

    def converged():
        snapshot = policy_snapshot(setup(), references)
        require(snapshot == policy_snapshot(setup(1), references), 'replica disagreement')
        return snapshot

    snapshot = converged()
    require(snapshot['realm'] == realm['id'], 'wrong realm')
    report.update(snapshot=snapshot, flows=snapshot['flows'], flowSha256=digest(canonical(snapshot['flows'])),
                  policySha256=digest(canonical([snapshot, report['binding']])), readyMs=now())
    proof = dict(run=run, routes=routes, policySha256=report['policySha256'], readyMs=report['readyMs'],
                 realm=realm['id'], client=snapshot['client'], user=user['id'])
    path = '/users/' + user['id']
    sessions = {s['id'] for s in api.call(path + '/sessions')}

    def sign_in(key):
        start = now()
        result = ceremony(browse, user, 'login', key)
        finish = now()
        require(result['session'] not in sessions and key_bytes(result['assertedKey']) == keys[key], 'stale login')
        sessions.add(result['session'])
        users, admin = events(setup())
        require(not any(x['time'] > report['binding']['boundMs'] and x['operationType'] != 'READ'
                        and x['resourceType'] not in ('USER', 'USER_SESSION') for x in admin), 'policy changed')
        credential = enrolled[keys[key]]['details']['public_key_credential_id']
        return audit_login(users, admin, dict(proof, readyMs=max(start, proof['readyMs'])), result, credential, finish)

    report['signIns'] = [sign_in(key) for key in ('primary', 'backup')]
    verify_pair(report['signIns'], proof)
    print('Both keys passed the same-token read checks.', flush=True)
    report['cancelMs'] = denied(setup(), browse, user, 'cancel')
    while int(time.time() // 30) <= user['lastStep']:
        time.sleep(0.5)
    report['denials'] = [negative_api(setup(i), user, other) for i in range(2)]
    api = setup()
    result = ceremony(browse, reader, 'reader', 'reader')
    require(result['list'] == 403 and result['replicas'] == [403, 403], 'reader denial')
    api.call(reader_path, 'DELETE', expected=204)
    api.call(reader_path, expected=404)
    report['reader'] = dict(master=result['replicas'], realms=403, deleted=404,
                            userRef=reference(run, reader['id']), effectiveRealmRoles=[], clientMappings=[])
    require(converged() == snapshot, 'pre-cleanup policy drift')
    api = setup()

    def guarded_close():
        window.check(switch=True)
        close_profile()

    cleanup_credentials(report, api, path, credentials, active, guarded_close)
    require(converged() == snapshot, 'post-cleanup policy drift')
    report['postRemoval'] = sign_in('primary')
    report['native'] = native_evidence(run, *events(setup()))
    verify_complete(report)
    user.pop('seed')
    print('Freezing working post-removal policy on both replicas.', flush=True)
    public()
    require(converged() == snapshot, 'freeze drift')
    frozen = [recovery.baseline_digest(setup(i)) for i in range(2)]
    recovery.agree(frozen)
    for i in range(2):
        require([setup(i).flow(k) for k in baseline.values()] == original, 'original drift')
    observer = setup()
    fault = dict(POLICY, webAuthnPolicyRpId='unrelated.lan.test')
    observer.put('', fault)
    detected = denied(observer, browse, user, 'locked')
    late = report['late'] = dict(detectedMs=detected, before=frozen, target=report['policySha256'])
    window.start(detected)
    nodes = service.open('late')
    recovery.check_fault(nodes, frozen, POLICY['webAuthnPolicyRpId'])
    require([recovery.continuity(node, other, other_digest, window) for node in nodes] == controls, 'late drift')
    window.check()
    nodes[0].put('', POLICY)
    late['rebind'] = recovery.confirm_rebind(nodes[0], service.start, client, POLICY, run)
    for node in nodes:
        require(policy_snapshot(node, references) == snapshot, 'policy drift')
    ready = now()
    fresh = ceremony(browse, user, 'login')
    finish = now()
    require(fresh['session'] not in sessions and key_bytes(fresh['assertedKey']) == keys['primary'], 'stale login')
    users, admins = events(nodes[0])
    require(not any(x['time'] > late['rebind']['timeMs'] and x['operationType'] != 'READ'
                    for x in admins), 'intervening mutation')
    restored = dict(proof, readyMs=ready, policySha256=digest(canonical([snapshot, late['rebind']])))
    credential = enrolled[keys['primary']]['details']['public_key_credential_id']
    late['signIn'] = audit_login(users, admins, restored, fresh, credential, finish)
    verify_sign_in(late['signIn'], restored)
    late['readyMs'] = ready
    late['denials'] = []
    for node in nodes:
        def pinned(data):
            return browse(dict(data, replica=node.replica))

        failure = denied(node, pinned, user, 'cancel')
        status, result = window(node.replica, dict(method='POST', path='/realms/master/protocol/openid-connect/token',
            form=dict(grant_type='password', client_id='admin-cli', username=user['username'], password=user['password'])))
        require(status == 400 and 'access_token' not in result and result['error'] == 'unauthorized_client',
                'grant denial')
        factors = node.call(path + '/credentials')
        require(not any(c['type'] == 'otp' for c in factors)
                and {key_bytes(json.loads(c['credentialData'])['credentialId']) for c in factors
                     if c['type'] == 'webauthn'} == inventory, 'factor drift')
        late['denials'].append(dict(replica=node.replica, cancelMs=failure, grant=400, remainingOtp=0))
    late['after'] = [recovery.baseline_digest(node) for node in nodes]
    late['controls'] = [recovery.continuity(node, other, other_digest, window) for node in nodes]
    recovery.check_state(True, late['after'], frozen[0], late['controls'] == controls,
                         all(d['grant'] == 400 for d in late['denials']))
    public()
    late['confirmedMs'] = now()
    late['rollbackMs'] = max(window.finish(), late['confirmedMs'] - detected)
    require(0 < late['rollbackMs'] < recovery.LIMIT_MS, 'timeout')
    late['recovery'] = service.close(lambda: events(observer), [('UPDATE', 'REALM', '')])
    report['native'] = service.timeline
    window.check()
    recovery.verify_recovery(report)
    public()
    report['publicFixture'] = 'ping and private path closures before and after'
    print('Post-removal restoration and rotation verified.', flush=True)
