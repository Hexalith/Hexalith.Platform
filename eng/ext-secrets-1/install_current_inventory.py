#!/usr/bin/env python3
"""Install a read-only current-inventory host; absent independent trust/mappings remain unavailable."""
import base64
from datetime import datetime, timezone
import errno
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import hmac
import uuid

from install_isolated_registry import Installer, NS, canonical, env_secret, kube, kjson, require_creation_identity, sha
from preload_isolated_image import preload
from provision_registry_identity import ISSUER
from observe_provider_metadata import observe
from native_journal import durable_write, journal_lock

METADATA_POLICY_NAME = 'ext-secrets-1-inventory-metadata-read'
METADATA_SECRET_NAME = 'ext-secrets-1-inventory-metadata-token'
METADATA_DISPLAY_NAME_PREFIX = 'ext-secrets-1-inventory-metadata'
METADATA_JOURNAL_FILENAME = 'metadata-credential-provisioning.json'
METADATA_LOCK_FILENAME = 'metadata-credential-provisioning.lock'
METADATA_TOKEN_TTL = '24h'
METADATA_TOKEN_MAX_TTL = '168h'
MAX_JOURNAL_BYTES = 1024 * 1024
RECONCILED_TERMINAL_PHASE = 'RevokedAndPolicyRemoved'


def application_request(token, *args, allowed=(0,)):
    script = ('IFS= read -r BAO_TOKEN || exit 65; export BAO_TOKEN; export BAO_ADDR=https://127.0.0.1:8200 '
              'BAO_CACERT=/openbao/userconfig/openbao-server-tls/ca.crt BAO_TLS_SERVER_NAME=hexalith-keys.openbao.svc.cluster.local BAO_SKIP_VERIFY=false; exec bao "$@"')
    return kube('exec', '-i', '-n', 'openbao', 'hexalith-keys-0', '--', 'sh', '-c', script, 'sh', *args,
                data=bytes(token) + b'\n', allowed=allowed)


def secret_identity(name):
    fields = kube('get', 'secret', name, '-n', NS, '--ignore-not-found', '-o',
        'jsonpath={.metadata.uid}{" "}{.metadata.resourceVersion}').stdout.decode().split()
    if not fields:
        return None
    if len(fields) != 2:
        raise RuntimeError('credential-secret-observation-malformed')
    return {'uid': fields[0], 'resourceVersion': fields[1]}


def read_pinned_credential_secret(name, identity):
    expected = require_creation_identity(identity)
    observed = kube('get', 'secret', name, '-n', NS, '--ignore-not-found', '-o',
                    'jsonpath={.data.token}{" "}{.metadata.uid}{" "}{.metadata.resourceVersion}').stdout.split()
    if len(observed) != 3:
        raise RuntimeError('credential-secret-observation-malformed')
    encoded, uid, version = observed
    if {'uid': uid.decode(), 'resourceVersion': version.decode()} != expected:
        raise RuntimeError('original-credential-secret-identity-changed')
    return bytearray(base64.b64decode(encoded, validate=True))


def delete_matching_credential_secret(name, token=None, *, identity=None):
    expected = require_creation_identity(identity)
    observed = secret_identity(name)
    if observed is None:
        return
    if observed != expected:
        raise RuntimeError('original-credential-secret-identity-changed-no-delete')
    if token is not None:
        decoded = read_pinned_credential_secret(name, expected)
        try:
            if not hmac.compare_digest(decoded, bytes(token)):
                raise RuntimeError('original-credential-secret-value-mismatch-no-delete')
        finally:
            decoded[:] = b'\0' * len(decoded)
    kube('delete', '--raw', '/api/v1/namespaces/' + NS + '/secrets/' + name, '-f', '-',
        data=canonical({'apiVersion': 'v1', 'kind': 'DeleteOptions', 'preconditions': expected}))


def cleanup_journaled_credential(installer, path, name, token=None):
    """Resume acknowledged cleanup only; unknown issuance/revocation/deletion never repeats an effect."""
    journal = json.loads(path.read_text())
    if journal.get('revocationPhase') != 'Acknowledged':
        if journal.get('revocationPhase') == 'Started' or not journal.get('accessor'):
            raise RuntimeError('original-credential-revocation-or-issuance-needs-reconciliation')
        recovered = None
        try:
            if token is None:
                recovered = read_pinned_credential_secret(name, journal.get('secretIdentity'))
                lookup = json.loads(application_request(recovered, 'token', 'lookup', '-format=json').stdout)['data']
                if lookup.get('accessor') != journal['accessor']:
                    raise RuntimeError('original-credential-accessor-changed-no-revocation')
                token = recovered
            journal['revocationPhase'] = 'Started'
            durable_write(path, journal)
            application_request(token, 'token', 'revoke', '-self')
            journal.update({'revocationPhase': 'Acknowledged', 'phase': 'Revoked'})
            durable_write(path, journal)
        finally:
            if recovered is not None:
                recovered[:] = b'\0' * len(recovered)
    if journal.get('secretRemovalPhase') == 'Acknowledged':
        return journal
    identity = journal.get('secretIdentity')
    if identity is None:
        if journal.get('secretCreationPhase') != 'NotStarted':
            raise RuntimeError('original-secret-creation-identity-required-for-cleanup')
    else:
        require_creation_identity(identity)
        if journal.get('secretRemovalPhase') == 'Started':
            if secret_identity(name) is not None:
                raise RuntimeError('original-secret-removal-outcome-needs-reconciliation')
        else:
            journal['secretRemovalPhase'] = 'Started'
            durable_write(path, journal)
            delete_matching_credential_secret(name, identity=identity)
    journal.update({'secretRemovalPhase': 'Acknowledged', 'phase': 'RevokedAndOwnedSecretRemoved'})
    durable_write(path, journal)
    return journal


def _utc_now():
    return datetime.now(timezone.utc).isoformat()


def _ensure_regular_or_absent_lock(lock_path):
    if os.path.islink(lock_path):
        raise RuntimeError('metadata-credential-lock-symlink-refused')
    if os.path.lexists(lock_path):
        info = os.lstat(lock_path)
        if not stat.S_ISREG(info.st_mode):
            raise RuntimeError('metadata-credential-lock-not-regular-file')


def _read_existing_journal(path):
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    except FileNotFoundError:
        return None
    except OSError as error:
        if error.errno == errno.ELOOP:
            raise RuntimeError('metadata-credential-journal-symlink-refused') from None
        raise RuntimeError('metadata-credential-journal-unreadable') from None
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            raise RuntimeError('metadata-credential-journal-not-regular-file')
        if info.st_size > MAX_JOURNAL_BYTES:
            raise RuntimeError('metadata-credential-journal-too-large')
        chunks = []
        total = 0
        while True:
            chunk = os.read(fd, min(65536, MAX_JOURNAL_BYTES + 1 - total))
            if not chunk:
                break
            total += len(chunk)
            if total > MAX_JOURNAL_BYTES:
                raise RuntimeError('metadata-credential-journal-too-large')
            chunks.append(chunk)
        raw = b''.join(chunks)
    finally:
        os.close(fd)
    try:
        journal = json.loads(raw.decode('utf-8'))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise RuntimeError('metadata-credential-journal-malformed') from None
    if not isinstance(journal, dict):
        raise RuntimeError('metadata-credential-journal-malformed')
    return journal


def _is_reconciled_terminal_journal(journal):
    secret_clean = (
        journal.get('secretCreationPhase') in (None, 'NotStarted')
        or journal.get('secretRemovalPhase') == 'Acknowledged'
    )
    return (
        journal.get('phase') == RECONCILED_TERMINAL_PHASE
        and journal.get('scopePolicyRemoved') is not False
        and journal.get('revocationPhase') in (None, 'Acknowledged')
        and journal.get('secretRemovalPhase') in (None, 'Acknowledged')
        and secret_clean
    )


def _best_effort_durable_write(path, journal):
    try:
        durable_write(path, journal)
    except OSError:
        pass  # A failed evidence filesystem must not suppress revocation or policy cleanup.


def _parse_orphan_token_response(raw_stdout):
    """Parse OpenBao create-orphan JSON without leaking raw stdout on error.

    Returns (application_token_or_None, accessor_or_None, duration_or_None, error_code_or_None).
    """
    if not isinstance(raw_stdout, (bytes, bytearray)):
        return None, None, None, 'metadata-credential-issuance-response-malformed'
    try:
        result = json.loads(raw_stdout)
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError):
        return None, None, None, 'metadata-credential-issuance-response-malformed'
    if not isinstance(result, dict):
        return None, None, None, 'metadata-credential-issuance-response-malformed'
    auth = result.get('auth')
    if not isinstance(auth, dict):
        return None, None, None, 'metadata-credential-issuance-response-malformed'

    raw_accessor = auth.get('accessor')
    accessor = raw_accessor if isinstance(raw_accessor, str) and raw_accessor else None

    raw_token = auth.pop('client_token', None)
    application_token = bytearray(raw_token.encode()) if isinstance(raw_token, str) and raw_token else None

    raw_duration = auth.get('lease_duration')
    duration = raw_duration if type(raw_duration) is int and raw_duration > 0 else None

    del result, auth, raw_token

    if accessor is None or application_token is None or duration is None:
        return application_token, accessor, duration, 'metadata-credential-issuance-response-malformed'
    return application_token, accessor, duration, None


def _revoke_accessor_and_policy(installer, journal_path, journal, accessor, policy_name):
    journal['phase'] = 'CleanupPending'
    journal['accessor'] = accessor
    journal['revocationPhase'] = 'Started'
    _best_effort_durable_write(journal_path, journal)
    try:
        installer.bao('write', 'auth/token/revoke-accessor', '-', data=canonical({'accessor': accessor}))
    except Exception:
        try:
            installer.bao('policy', 'delete', policy_name)
            journal['scopePolicyRemoved'] = True
        except Exception:
            journal['scopePolicyRemoved'] = False
        _best_effort_durable_write(journal_path, journal)
        raise
    journal['revocationPhase'] = 'Acknowledged'
    journal['phase'] = 'Revoked'
    _best_effort_durable_write(journal_path, journal)
    try:
        installer.bao('policy', 'delete', policy_name)
        journal['scopePolicyRemoved'] = True
    except Exception:
        journal['scopePolicyRemoved'] = False
        _best_effort_durable_write(journal_path, journal)
        raise
    journal['phase'] = RECONCILED_TERMINAL_PHASE
    _best_effort_durable_write(journal_path, journal)


def _find_orphaned_accessor(installer, issuance_id, display_name, policy_name):
    raw_accessors = installer.bao('list', '-format=json', 'auth/token/accessors').stdout
    try:
        accessors = json.loads(raw_accessors)
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError):
        raise RuntimeError('metadata-credential-reconciliation-accessors-malformed') from None
    if not isinstance(accessors, list) or any(not isinstance(item, str) or not item for item in accessors):
        raise RuntimeError('metadata-credential-reconciliation-accessors-malformed')
    accepted_display_names = (display_name, 'token-' + display_name)
    matches = []
    for candidate in accessors:
        raw_lookup = installer.bao(
            'write', '-format=json', 'auth/token/lookup-accessor', '-',
            data=canonical({'accessor': candidate}),
        ).stdout
        try:
            lookup = json.loads(raw_lookup)
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError):
            raise RuntimeError('metadata-credential-reconciliation-lookup-malformed') from None
        data = lookup.get('data') if isinstance(lookup, dict) else None
        if not isinstance(data, dict):
            raise RuntimeError('metadata-credential-reconciliation-lookup-malformed')
        meta = data.get('meta')
        if (
            data.get('accessor', candidate) == candidate
            and data.get('orphan') is True
            and data.get('display_name') in accepted_display_names
            and isinstance(meta, dict)
            and meta.get('issuance_id') == issuance_id
            and meta.get('policy') == policy_name
        ):
            matches.append(candidate)
    if len(matches) > 1:
        raise RuntimeError('metadata-credential-reconciliation-ambiguous-match')
    return matches[0] if matches else None


def reconcile_pending_metadata_credential(installer):
    """Reconcile an unresolved metadata-credential journal via its pre-issuance recovery identity."""
    evidence = Path(installer.evidence)
    journal_path = evidence / METADATA_JOURNAL_FILENAME
    lock_path = evidence / METADATA_LOCK_FILENAME
    _ensure_regular_or_absent_lock(lock_path)
    with journal_lock(lock_path):
        journal = _read_existing_journal(journal_path)
        if journal is None:
            raise RuntimeError('metadata-credential-journal-missing')
        phase = journal.get('phase')
        if phase == RECONCILED_TERMINAL_PHASE:
            if not _is_reconciled_terminal_journal(journal):
                raise RuntimeError('metadata-credential-journal-malformed')
            return journal
        if phase not in ('IssuanceStarted', 'IssuanceUnknown', 'CleanupPending', 'Revoked'):
            raise RuntimeError('metadata-credential-reconciliation-unsupported-phase')
        if (
            journal.get('secretCreationPhase') not in (None, 'NotStarted')
            and journal.get('secretRemovalPhase') != 'Acknowledged'
        ):
            raise RuntimeError('metadata-credential-secret-reconciliation-required')
        policy_name = journal.get('policy')
        issuance_id = journal.get('issuanceId')
        display_name = journal.get('displayName')
        if not all(isinstance(value, str) and value for value in (policy_name, issuance_id, display_name)):
            raise RuntimeError('metadata-credential-recovery-identity-missing')

        if journal.get('revocationPhase') != 'Acknowledged':
            accessor = journal.get('accessor')
            if isinstance(accessor, str) and accessor:
                matched_accessor = accessor
            else:
                matched_accessor = _find_orphaned_accessor(installer, issuance_id, display_name, policy_name)
                if matched_accessor is not None:
                    journal['accessor'] = matched_accessor
                    journal['orphanedTokenFound'] = True
                else:
                    journal['orphanedTokenFound'] = False
            if matched_accessor is not None:
                journal['revocationPhase'] = 'Started'
                durable_write(journal_path, journal)
                installer.bao('write', 'auth/token/revoke-accessor', '-', data=canonical({'accessor': matched_accessor}))
            journal['revocationPhase'] = 'Acknowledged'
            journal['phase'] = 'Revoked'
            journal['reconciledAt'] = _utc_now()
            durable_write(journal_path, journal)

        if not journal.get('scopePolicyRemoved'):
            names = json.loads(installer.bao('policy', 'list', '-format=json').stdout)
            if policy_name in names:
                installer.bao('policy', 'delete', policy_name)
            journal['scopePolicyRemoved'] = True
        journal['phase'] = RECONCILED_TERMINAL_PHASE
        journal['reconciledAt'] = _utc_now()
        durable_write(journal_path, journal)
        return journal


def create_metadata_credential(installer):
    evidence = Path(installer.evidence)
    journal_path = evidence / METADATA_JOURNAL_FILENAME
    lock_path = evidence / METADATA_LOCK_FILENAME
    _ensure_regular_or_absent_lock(lock_path)
    with journal_lock(lock_path):
        prior = _read_existing_journal(journal_path)
        if prior is not None and not _is_reconciled_terminal_journal(prior):
            raise RuntimeError('metadata-credential-issuance-recovery-required-no-repeat')

        policy_name = METADATA_POLICY_NAME
        names = json.loads(installer.bao('policy', 'list', '-format=json').stdout)
        assert policy_name not in names
        policy = ('path "ext-secrets-1-isolated/metadata" { capabilities = ["list"] }\n'
                  'path "ext-secrets-1-isolated/metadata/*" { capabilities = ["read", "list"] }\n'
                  'path "auth/token/lookup-self" { capabilities = ["read"] }\n'
                  'path "auth/token/renew-self" { capabilities = ["update"] }\n')
        policy += 'path "auth/token/revoke-self" { capabilities = ["update"] }\n'
        policy += 'path "sys/capabilities-self" { capabilities = ["update"] }\n'
        if kube('get', 'secret', METADATA_SECRET_NAME, '-n', NS, '--ignore-not-found', '-o', 'name').stdout.strip():
            raise RuntimeError('metadata-credential-secret-already-exists')

        installer.bao('policy', 'write', policy_name, '-', data=policy.encode())

        issuance_id = str(uuid.uuid4())
        display_name = METADATA_DISPLAY_NAME_PREFIX + '-' + issuance_id
        secret_reference = NS + '/Secret/' + METADATA_SECRET_NAME + '#token'
        recovery_meta = {
            'issuance_id': issuance_id,
            'policy': policy_name,
            'secret_reference': secret_reference,
        }
        journal = {
            'phase': 'IssuanceStarted',
            'issuanceId': issuance_id,
            'displayName': display_name,
            'recoveryMeta': recovery_meta,
            'policy': policy_name,
            'lifetime': METADATA_TOKEN_TTL,
            'maximumLifetime': METADATA_TOKEN_MAX_TTL,
            'renewable': True,
            'startedAt': _utc_now(),
            'accessor': None,
            'secretReference': secret_reference,
            'secretCreationPhase': 'NotStarted',
            'revocationPhase': 'NotStarted',
            'scopePolicyRemoved': False,
        }
        try:
            if prior is not None:
                archive_path = journal_path.with_name(journal_path.stem + '-prior-' + str(uuid.uuid4()) + '.json')
                durable_write(archive_path, prior, create_only=True)
                durable_write(journal_path, journal)
            else:
                durable_write(journal_path, journal, create_only=True)
        except Exception:
            try:
                installer.bao('policy', 'delete', policy_name)
            except Exception:
                pass
            raise

        application_token = None
        accessor = None
        parse_error = None
        secret_creation_started = False
        secret_identity_value = None
        try:
            created = installer.bao('write', '-format=json', 'auth/token/create-orphan', '-', data=canonical({
                'policies': [policy_name],
                'no_default_policy': True,
                'display_name': display_name,
                'meta': recovery_meta,
                'ttl': METADATA_TOKEN_TTL,
                'explicit_max_ttl': METADATA_TOKEN_MAX_TTL,
                'renewable': True,
            }))
            application_token, accessor, duration, parse_error = _parse_orphan_token_response(created.stdout)
            if accessor is not None:
                journal['accessor'] = accessor
            if parse_error is not None:
                raise RuntimeError(parse_error)
            journal.update({
                'phase': 'Issued',
                'accessor': accessor,
                'leaseDuration': duration,
                'issuedAt': _utc_now(),
            })
            durable_write(journal_path, journal)
            journal['secretCreationPhase'] = 'Started'
            try:
                durable_write(journal_path, journal)
            except Exception:
                journal['secretCreationPhase'] = 'NotStarted'
                raise
            secret_creation_started = True
            secret_identity_value = installer.secret(METADATA_SECRET_NAME, {'token': bytes(application_token).decode()})
            if isinstance(secret_identity_value, dict) and 'uid' in secret_identity_value and 'resourceVersion' in secret_identity_value:
                journal['secretIdentity'] = require_creation_identity(secret_identity_value)
            journal.update({'phase': 'Stored', 'secretCreationPhase': 'Created'})
            durable_write(journal_path, journal)
            return application_token, accessor, duration, policy
        except Exception:
            if parse_error is not None and accessor is not None:
                try:
                    _revoke_accessor_and_policy(installer, journal_path, journal, accessor, policy_name)
                finally:
                    if application_token is not None:
                        application_token[:] = b'\0' * len(application_token)
                raise
            if application_token is None:
                journal['phase'] = 'IssuanceUnknown'
                try:
                    installer.bao('policy', 'delete', policy_name)
                    journal['scopePolicyRemoved'] = True
                except Exception:
                    journal['scopePolicyRemoved'] = False
                _best_effort_durable_write(journal_path, journal)
                raise
            # Cleanup only this attempt's new token. The accessor (or pre-issuance
            # recovery identity if accessor was absent) survives even if Secret
            # publication and subsequent cleanup both fail.
            journal['phase'] = 'CleanupPending'
            journal['revocationPhase'] = 'Started'
            _best_effort_durable_write(journal_path, journal)
            try:
                try:
                    application_request(application_token, 'token', 'revoke', '-self')
                except Exception:
                    if accessor is None:
                        journal['phase'] = 'IssuanceUnknown'
                        try:
                            installer.bao('policy', 'delete', policy_name)
                            journal['scopePolicyRemoved'] = True
                        except Exception:
                            journal['scopePolicyRemoved'] = False
                        _best_effort_durable_write(journal_path, journal)
                    raise
                journal['revocationPhase'] = 'Acknowledged'
                journal['phase'] = 'Revoked'
                _best_effort_durable_write(journal_path, journal)
                if secret_creation_started:
                    # Publication may have succeeded before the API response was lost.
                    # Delete only a Secret containing this newly issued token and pin
                    # both UID/resourceVersion in the native deletion precondition.
                    journal['secretRemovalPhase'] = 'Started'
                    _best_effort_durable_write(journal_path, journal)
                    if 'secretIdentity' in journal:
                        delete_matching_credential_secret(
                            METADATA_SECRET_NAME, application_token, identity=journal['secretIdentity']
                        )
                    else:
                        delete_matching_credential_secret(METADATA_SECRET_NAME, application_token)
                    journal['secretRemovalPhase'] = 'Acknowledged'
                    _best_effort_durable_write(journal_path, journal)
                installer.bao('policy', 'delete', policy_name)
                journal['scopePolicyRemoved'] = True
                journal['phase'] = RECONCILED_TERMINAL_PHASE
                _best_effort_durable_write(journal_path, journal)
            finally:
                application_token[:] = b'\0' * len(application_token)
            raise


def install(installer, image):
    receipts = json.loads((installer.evidence / 'native-enrollment-receipts.json').read_text())['tenants']
    assert len(receipts) == 2 and all(item['currentEnrollment'] == 'Active' for item in receipts)
    policy_name = 'ext-secrets-1-inventory-metadata-read'
    application_token, accessor, duration, policy = create_metadata_credential(installer)
    try:
        def application(*args, allowed=(0,)):
            return application_request(application_token, *args, allowed=allowed)
        for forbidden in ['ext-secrets-1-isolated/data/*', 'secret/data/*', 'sys/mounts', 'sys/policies/acl/*']:
            assert json.loads(application('token', 'capabilities', '-format=json', forbidden).stdout) == ['deny']
        observation = observe(installer)
        observation.update({'policyReference': 'openbao/policy/' + policy_name, 'policySha256': sha(policy.encode()),
                            'credentialAccessor': accessor, 'credentialInitialTtlSeconds': duration,
                            'credentialMaximumLifetimeSeconds': 604800})
        installer.write('provider-metadata-observation.json', observation)
    finally:
        application_token[:] = b'\0' * len(application_token)
    configuration_path = installer.evidence / 'runtime-reference.json'
    original = Path('/home/administrator/hexalith-secrets-evidence/ext-secrets-1/provider-inventory-installation-20261017T072855253627Z/runtime-reference.json')
    config = json.loads(original.read_bytes())
    config['runtime']['tenantA'] = receipts[0]['tenantId']
    config['runtime']['tenantB'] = receipts[1]['tenantId']
    tenant_host = kjson('get', 'deployment', 'tenants', '-n', NS)
    config['runtime']['tenantInventoryReference'] = NS + '/Deployment/tenants@uid:' + tenant_host['metadata']['uid']
    # The registry IdP is not independent secrets trust; keep all those unknown fields null.
    for field in ['currentInventoryAuthorityReference', 'profileReference', 'currentRevocationReference', 'publicTrustReference',
                  'issuer', 'audience', 'profileVersion', 'profileNotBefore', 'profileValidUntil', 'providerBinding', 'hmacCredentialReference']:
        assert config['runtime'][field] is None
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import qualify
    configuration_path.write_bytes(canonical(config) + b'\n')
    qualify.read_public_configuration(configuration_path)
    for name, field in [('app', 'inventory-app'), ('dapr', 'inventory-dapr')]:
        installer.secret('ext-secrets-1-inventory-' + name + '-token', {'token': installer.secret_field('ext-secrets-1-registry-channels', field)})
    installer.create({'apiVersion': 'v1', 'kind': 'ConfigMap', 'metadata': {'name': 'ext-secrets-1-inventory-runtime'},
                      'data': {'runtime-reference.json': configuration_path.read_text()}})
    installer.create({'apiVersion': 'v1', 'kind': 'ConfigMap', 'metadata': {'name': 'ext-secrets-1-inventory-permitted-references'},
                      'data': {'permitted-references.json': json.dumps({'permittedReferences': []})}})
    installer.create({'apiVersion': 'dapr.io/v1alpha1', 'kind': 'Configuration', 'metadata': {'name': 'ext-secrets-1-inventory'},
                      'spec': {'accessControl': {'defaultAction': 'deny', 'trustDomain': 'cluster.local', 'policies': []}}})
    preload(installer, image)
    env = [env_secret('APP_API_TOKEN', 'ext-secrets-1-inventory-app-token', 'token'), env_secret('DAPR_API_TOKEN', 'ext-secrets-1-inventory-dapr-token', 'token')]
    env += [{'name': name, 'value': value} for name, value in {
        'ASPNETCORE_ENVIRONMENT': 'Production', 'ASPNETCORE_HTTP_PORTS': '8080', 'Logging__LogLevel__Default': 'Warning',
        'Inventory__RuntimeReferenceFile': '/var/run/inventory-runtime/runtime-reference.json',
        'Inventory__PermittedReferencesFile': '/var/run/inventory-allowlist/permitted-references.json',
        'Inventory__ProviderCaFile': '/var/run/openbao-ca/ca.pem', 'Inventory__RegistryCaFile': '/var/run/registry-idp-ca/ca.pem',
        'Inventory__ProviderCredentialFile': '/var/run/inventory-metadata/token', 'Inventory__RegistryCredentialFile': '/var/run/inventory-registry/client-secret',
        'Inventory__RegistryTokenEndpoint': ISSUER + '/protocol/openid-connect/token', 'SSL_CERT_FILE': '/var/run/registry-idp-ca/ca.pem'}.items()]
    volumes = [
        {'name': 'runtime', 'configMap': {'name': 'ext-secrets-1-inventory-runtime'}},
        {'name': 'allowlist', 'configMap': {'name': 'ext-secrets-1-inventory-permitted-references'}},
        {'name': 'provider-ca', 'configMap': {'name': 'ext-secrets-1-openbao-ca'}},
        {'name': 'registry-ca', 'configMap': {'name': 'ext-secrets-1-registry-idp-ca'}},
        {'name': 'metadata', 'secret': {'secretName': 'ext-secrets-1-inventory-metadata-token', 'defaultMode': 288}},
        {'name': 'registry-credential', 'secret': {'secretName': 'ext-secrets-1-registry-oidc-inventory', 'defaultMode': 288}}]
    mounts = [{'name': name, 'mountPath': path, 'readOnly': True} for name, path in [
        ('runtime', '/var/run/inventory-runtime'), ('allowlist', '/var/run/inventory-allowlist'), ('provider-ca', '/var/run/openbao-ca'),
        ('registry-ca', '/var/run/registry-idp-ca'), ('metadata', '/var/run/inventory-metadata'), ('registry-credential', '/var/run/inventory-registry')]]
    installer.deployment('inventory', image, 8080, env, [], 1654, 'ext-secrets-1-inventory', volumes, mounts,
                         {'dapr.io/enabled': 'true', 'dapr.io/app-id': 'ext-secrets-1-inventory', 'dapr.io/app-port': '8080',
                          'dapr.io/app-token-secret': 'ext-secrets-1-inventory-app-token', 'dapr.io/api-token-secret': 'ext-secrets-1-inventory-dapr-token',
                          'dapr.io/config': 'ext-secrets-1-inventory'})
    installer.write('inventory-host-installation.json', {'image': image, 'installedAppId': 'ext-secrets-1-inventory',
        'activeInventoryAuthorityReference': None, 'nativeTenantInventoryReference': config['runtime']['tenantInventoryReference'],
        'providerBinding': None, 'restrictedProviderDataCredentialReference': None, 'metadataCredentialReference': NS + '/Secret/ext-secrets-1-inventory-metadata-token#token',
        'registryReadCredentialReference': NS + '/Secret/ext-secrets-1-registry-oidc-inventory',
        'runtimeReference': str(configuration_path), 'independentSecretsTrustEstablished': False, 'exactPermittedReferenceCount': 0,
        'qualificationPassed': False, 'dependencyAvailable': False, 'contractOperations': 0})


if __name__ == '__main__':
    instance = Installer(sys.argv[1])
    instance.created = json.loads((instance.evidence / 'created-resource-references.json').read_text())
    try:
        install(instance, sys.argv[2])
        print('read-only inventory host installed; absent independent prerequisites remain null and unavailable')
    except Exception as error:
        instance.write('inventory-installation-failure.json', {'exceptionType': type(error).__name__, 'reason': str(error) if isinstance(error, RuntimeError) else 'sanitized-installation-failure'})
        raise SystemExit(1) from None
    finally:
        instance.close()
