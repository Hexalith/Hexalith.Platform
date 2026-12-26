"""Offline identity checks for the disposable shared HTTPS route rehearsal.

The caller supplies fresh Kubernetes observations and owns withdrawal. A
successful comparison never authorizes publishing or restoring a route.
"""
from dataclasses import dataclass
from ipaddress import IPv4Address
from math import isfinite
from uuid import UUID


def _require(condition):
    if not condition:
        raise ValueError('proxy-observation-refused')


def _field(obj, key):
    value = obj[key]
    _require(isinstance(value, str) and value.strip() == value and value)
    return value


def _identity(obj):
    meta = obj['metadata']
    _require('deletionTimestamp' not in meta)
    return tuple(_field(meta, k) for k in ('namespace', 'name', 'uid', 'resourceVersion'))


def _pod(pod, expected_ip, *, gate=False):
    _require(pod['kind'] == 'Pod' and pod['apiVersion'] == 'v1')
    status = pod['status']
    _require(status['phase'] == 'Running' and status['podIP'] == expected_ip)
    _require(str(IPv4Address(expected_ip)) == expected_ip)
    required = ['Ready', 'ContainersReady']
    if gate:
        required.append('platform.hexalith.io/private-proxy-verified')
    for kind in required:
        _require([c['status'] for c in status['conditions'] if c['type'] == kind] == ['True'])
    container, = status['containerStatuses']
    _require(container['ready'] is True and 'running' in container['state'])
    count = container['restartCount']
    _require(type(count) is int and count >= 0)
    return (_identity(pod), expected_ip, _field(container, 'containerID'), count)


@dataclass(frozen=True)
class Observation:
    edge: tuple
    proxy: tuple
    endpoint_slice: tuple


def observe(edge, proxy, slices, *, peer_ip, listener_ip):
    """Require one ready IPv4 endpoint for the private-tls Service."""
    try:
        _require(peer_ip != listener_ip)
        sender = _pod(edge, peer_ip)
        receiver = _pod(proxy, listener_ip, gate=True)
        namespace, name, uid, _ = receiver[0]
        _require(sender[0][2] != uid)
        item, = slices
        _require(item['kind'] == 'EndpointSlice' and item['apiVersion'] == 'discovery.k8s.io/v1')
        identity = _identity(item)
        _require(identity[0] == namespace and item['addressType'] == 'IPv4')
        _require(item['metadata']['labels']['kubernetes.io/service-name'] == 'private-tls')
        port, = item['ports']
        _require(port['port'] == 9443 and port['protocol'] == 'TCP' and port['name'] == 'tls')
        endpoint, = item['endpoints']
        _require(endpoint['addresses'] == [listener_ip])
        health = endpoint['conditions']
        _require(health['ready'] is True and health['serving'] is True and health['terminating'] is False)
        ref = endpoint['targetRef']
        _require((ref['kind'], ref['namespace'], ref['name'], ref['uid']) == ('Pod', namespace, name, uid))
        return Observation(sender, receiver, identity)
    except (ValueError, KeyError, TypeError, AttributeError):
        raise ValueError('proxy-observation-refused') from None


class Withdrawal:
    """A one-way decision. Version drift includes changes between polls."""

    def __init__(self, expected, deadline, clock):
        _require(type(expected) is Observation and clock() < deadline)
        self._expected = expected
        self._deadline = deadline
        self._clock = clock
        self._withdraw = False

    def required(self, read):
        if not self._withdraw:
            # Latch first so even an interrupted observation leaves us closed.
            self._withdraw = True
            try:
                if (self._clock() < self._deadline and read() == self._expected
                        and self._clock() < self._deadline):
                    self._withdraw = False
            except (OSError, ValueError, TypeError, KeyError):
                pass
        return self._withdraw


def proxy_pulse(pod_uid):
    """One line on an already authenticated, single-observation TLS channel.

    The observer uses the pinned proxy UID. The receiver derives its own
    expected line from metadata.uid supplied directly by the Downward API.
    """
    try:
        _require(type(pod_uid) is str and str(UUID(pod_uid)) == pod_uid and UUID(pod_uid).int)
    except ValueError:
        raise ValueError('proxy-observation-refused') from None
    return b'B2/1 ' + pod_uid.encode('ascii') + b'\n'


class ProxyLifetime:
    """Local deadline for a single proxy process in the isolated rehearsal.

    Only the caller can authenticate the observer. Start each validity interval
    before the observation so a delayed result cannot extend its own lifetime.
    A fresh process needs a new, independently authorized run.
    """

    def __init__(self, clock, interval, maximum, *, pod_uid):
        self._pulse = proxy_pulse(pod_uid)
        _require(isfinite(interval) and isfinite(maximum) and 0 < interval <= maximum)
        self._clock = clock
        self._last = clock()
        self._start = self._last
        self._interval = interval
        self._limit = self._last + maximum
        _require(isfinite(self._limit))
        self._until = None
        self._closed = False

    def _now(self):
        now = self._clock()
        if (not isfinite(now) or now < self._last or now >= self._limit
                or (self._until is not None and now >= self._until)):
            self._closed = True
        self._last = now
        return now

    def confirm(self, started, pulse):
        if type(pulse) is not bytes or pulse != self._pulse:
            self._closed = True
            return False
        now = self._now()
        if (not isfinite(started) or started > now or started < self._start
                or (self._until is not None and started == self._start)
                or now >= started + self._interval):
            return False
        if self._closed:
            return False
        self._start = started
        self._until = min(self._limit, started + self._interval)
        return True

    def active(self):
        self._now()
        return not self._closed and self._until is not None
