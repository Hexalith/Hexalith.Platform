// Synthetic browser-boundary checks. No Playwright install, network, or external keys.
const test = require('node:test')
const assert = require('node:assert/strict')
const crypto = require('node:crypto')
const { EventEmitter } = require('node:events')
const { replicaReads, verifyExchange } = require('./mfa.cjs')

const origin = 'https://admin.lan.test'
const issuer = origin + '/realms/master'
const client = 'security-admin-console'

test('validate signed paired tokens and reject substitution within one session', async () => {
  const keys = crypto.generateKeyPairSync('rsa', { modulusLength: 2048 })
  const header = { alg: 'RS256', kid: 'fixture' }
  const jwk = { ...keys.publicKey.export({ format: 'jwk' }), ...header, use: 'sig' }
  const page = { evaluate: async () => [jwk] }
  const request = { method: () => 'POST', redirectedFrom: () => null,
    postData: () => 'client_id=' + client + '&grant_type=authorization_code&code=fake' }
  const response = { request: () => request, fromServiceWorker: () => false,
    url: () => issuer + '/protocol/openid-connect/token' }
  const now = Math.floor(Date.now() / 1000)
  const encode = obj => Buffer.from(JSON.stringify(obj)).toString('base64url')
  const sign = fields => {
    const payload = { iss: issuer, azp: client, sid: 'fixture', iat: now, exp: now + 300,
      amr: ['pwd', 'webauthn'], jti: 'issued', typ: 'Bearer', ...fields }
    const input = encode(header) + '.' + encode(payload)
    return input + '.' + crypto.sign('RSA-SHA256', Buffer.from(input), keys.privateKey).toString('base64url')
  }
  const access = sign({})
  const id = { aud: client, auth_time: now, typ: 'ID', sub: 'subject', jti: 'identity',
    at_hash: crypto.createHash('sha256').update(access).digest().subarray(0, 16).toString('base64url') }
  const verify = (token, changes = {}) => verifyExchange(page, response, token, sign({ ...id, ...changes }))
  assert.deepEqual(await verify(access), { tokenId: 'issued', expiresMs: (now + 120) * 1000 })
  await assert.rejects(verify(sign({ jti: 'another' })))
  await assert.rejects(verify(access.replace(/\.[^.]+$/, '.invalid')))
  for (const change of [{ exp: now }, { sid: 'other' }, { iss: 'other' }, { azp: 'other' },
    { aud: 'other' }, { amr: ['pwd'] }, { at_hash: 'other' }]) {
    await assert.rejects(verify(access, change))
  }
})

test('observe actual requests and reject a different bearer, redirect or alternate credentials', async t => {
  t.mock.method(globalThis, 'fetch', async (path, options) => {
    assert.equal(path, '/admin/realms/master')
    assert.equal(options.cache, 'no-store')
    assert.equal(options.credentials, 'omit')
    assert.equal(options.redirect, 'error')
    return new Response('{}')
  })
  const page = new EventEmitter()
  let override
  page.evaluate = async (send, { path, token, node }) => {
    await send({ path, token, node })
    const headers = { 'x-fixture-node': String(node), authorization: 'Bearer ' + token }
    const request = { url: () => origin + path, method: () => 'GET', headers: () => headers,
      redirectedFrom: () => null, redirectedTo: () => null, allHeaders: async () => headers,
      response: async () => ({ status: () => 200, fromServiceWorker: () => false,
        headerValue: () => String(node), json: async () => ({ realm: 'master' }) }) }
    page.emit('request', { ...request, ...override })
  }
  const pair = () => replicaReads(page, 'synthetic', false)
  assert.equal((await pair()).length, 2)
  for (override of [
    { allHeaders: async () => ({ 'x-fixture-node': '0', authorization: 'Bearer different' }) },
    { allHeaders: async () => ({ 'x-fixture-node': '0', authorization: 'Bearer synthetic', cookie: 'other' }) },
    { redirectedTo: () => ({}) }, { method: () => 'PUT' },
    { response: async () => ({ fromServiceWorker: () => true }) }
  ]) await assert.rejects(pair())
  // A cache hit or page stub may return a successful body without sending a request.
  page.evaluate = async () => ({ status: 200 })
  await assert.rejects(pair())
  assert.equal(page.listenerCount('request'), 0)
})
