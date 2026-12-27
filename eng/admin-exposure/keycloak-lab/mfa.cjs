// Runs only inside the disposable pilot. Each ceremony gets a new Chromium profile.
const assert = require('node:assert/strict')
const fs = require('node:fs')
const origin = 'https://admin.lan.test'
let phase = 'launch'

const crypto = require('node:crypto')
const issuer = origin + '/realms/master'
const tokenUrl = issuer + '/protocol/openid-connect/token'
const master = '/admin/realms/master'
const consoleClient = 'security-admin-console'

function verifiedClaims(token, keys, type) {
  const segments = token.split('.')
  assert.equal(segments.length, 3)
  const [header, payload, signature] = segments
  const { alg, kid } = JSON.parse(Buffer.from(header, 'base64url'))
  assert.equal(alg, 'RS256')
  assert.ok(kid)
  const matches = keys.filter(k => k.kid === kid && k.use === 'sig' && k.alg === alg && k.kty === 'RSA')
  assert.equal(matches.length, 1)
  const key = crypto.createPublicKey({ key: matches[0], format: 'jwk' })
  assert.ok(crypto.verify('RSA-SHA256', Buffer.from(header + '.' + payload), key, Buffer.from(signature, 'base64url')))
  const claims = JSON.parse(Buffer.from(payload, 'base64url'))
  assert.equal(claims.typ, type)
  assert.equal(claims.iss, issuer)
  assert.equal(claims.azp, consoleClient)
  assert.ok(claims.sid && claims.jti)
  const now = Math.floor(Date.now() / 1000)
  assert.ok(Number.isInteger(claims.iat) && claims.iat <= now && Number.isInteger(claims.exp) && now < claims.exp)
  if (claims.nbf !== undefined) assert.ok(Number.isInteger(claims.nbf) && claims.nbf <= now)
  assert.ok(Array.isArray(claims.amr))
  assert.deepEqual([...claims.amr].sort(), ['pwd', 'webauthn'])
  return claims
}

async function verifyExchange(page, response, access, id) {
  const request = response.request()
  assert.equal(response.url(), tokenUrl)
  assert.equal(request.method(), 'POST')
  assert.ok(!request.redirectedFrom() && !response.fromServiceWorker())
  const form = new URLSearchParams(request.postData())
  assert.deepEqual(form.getAll('grant_type'), ['authorization_code'])
  assert.deepEqual(form.getAll('client_id'), [consoleClient])
  assert.ok(form.get('code'))
  const keys = await page.evaluate(async url => {
    const res = await fetch(url, { credentials: 'omit', redirect: 'error', cache: 'no-store' })
    if (!res.ok) throw new Error('issuer keys')
    return (await res.json()).keys
  }, issuer + '/protocol/openid-connect/certs')
  const claims = verifiedClaims(access, keys, 'Bearer')
  const identity = verifiedClaims(id, keys, 'ID')
  assert.equal(identity.aud, consoleClient)
  // The pinned lightweight access token omits sub and aud. The signed ID token binds
  // its subject and console audience to these exact bytes via OIDC at_hash.
  assert.ok(identity.sub)
  if (claims.sub !== undefined) assert.equal(identity.sub, claims.sub)
  assert.equal(claims.aud, undefined)
  const atHash = crypto.createHash('sha256').update(access).digest().subarray(0, 16)
  assert.equal(identity.at_hash, atHash.toString('base64url'))
  assert.equal(identity.sid, claims.sid)
  assert.ok(Number.isInteger(identity.auth_time) && identity.auth_time <= identity.iat)
  return { tokenId: claims.jti, expiresMs: Math.min(claims.exp, identity.exp, identity.auth_time + 120) * 1000 }
}

// Only count explicit pilot requests observed on the network, never incidental console traffic.
async function replicaReads(page, token, reader) {
  const requests = []
  const observe = request => {
    if (request.headers()['x-fixture-node'] !== undefined) requests.push(request)
  }
  page.on('request', observe)
  const reads = []
  try {
    for (const node of [0, 1]) {
      const startMs = Date.now()
      await page.evaluate(async ({ path, token, node }) => {
        const response = await fetch(path, {
          headers: { Authorization: 'Bearer ' + token, 'X-Fixture-Node': String(node) },
          credentials: 'omit', redirect: 'error', cache: 'no-store'
        })
        await response.arrayBuffer()
      }, { path: master, token, node })
      const endMs = Date.now()
      assert.equal(requests.length, node + 1)
      const request = requests[node]
      assert.equal(request.url(), origin + master)
      assert.equal(request.method(), 'GET')
      assert.ok(!request.redirectedFrom() && !request.redirectedTo())
      const headers = await request.allHeaders()
      assert.equal(headers['x-fixture-node'], String(node))
      const tokenMatch = headers.authorization === 'Bearer ' + token
      assert.ok(tokenMatch && !headers.cookie)
      const response = await request.response()
      assert.ok(response && !response.fromServiceWorker())
      const marker = await response.headerValue('x-fixture-served')
      assert.equal(marker, String(node))
      assert.equal(response.status(), reader ? 403 : 200)
      const record = { node, served: Number(marker), method: request.method(), path: master,
        startMs, endMs, status: response.status(), tokenMatch }
      if (!reader) {
        const { id, realm, browserFlow, directGrantFlow } = await response.json()
        Object.assign(record, { realmId: id, realm, browserFlow, directGrantFlow })
      }
      reads.push(record)
    }
    assert.equal(requests.length, 2)
    return reads
  } finally {
    page.off('request', observe)
  }
}


async function exercise({ username, password, totp, mode, key, replica }) {
  const db = '/var/tmp/.local/share/pki/nssdb'
  if (!fs.existsSync(db)) {
    fs.cpSync('/nss', db, { recursive: true })
    for (const file of fs.readdirSync(db)) fs.chmodSync(db + '/' + file, 0o600)
  }
  const { chromium } = require('/playwright-core')
  const browser = await chromium.launch({
    env: { ...process.env, LD_LIBRARY_PATH: '/ms-playwright/firefox-1522/firefox' },
    executablePath: '/ms-playwright/chromium_headless_shell-1223/chrome-headless-shell-linux64/chrome-headless-shell',
    args: ['--no-proxy-server']
  })
  try {
    const page = await browser.newPage({ serviceWorkers: 'block' })
    page.setDefaultTimeout(10000)
    if (replica !== undefined) {
      assert.ok(mode === 'cancel' && [0, 1].includes(replica))
      await page.setExtraHTTPHeaders({ 'X-Fixture-Node': String(replica) })
    }
    const errors = []
    page.on('pageerror', () => errors.push('script'))
    await page.route('**/*', route => {
      if (new URL(route.request().url()).origin === origin) return route.continue()
      errors.push('origin')
      return route.abort()
    })
    const ceremonies = []
    const rejected = []
    await page.exposeFunction('rejected', name => rejected.push(name))
    await page.exposeFunction('recordFlags', (method, flags, rp, uv) => ceremonies.push([method, flags & 5, rp, uv]))
    await page.addInitScript(cancel => {
      for (const method of ['create', 'get']) {
        const original = navigator.credentials[method].bind(navigator.credentials)
        navigator.credentials[method] = async options => {
          if (cancel && method === 'get') {
            const controller = new AbortController()
            options.signal = controller.signal
            setTimeout(() => controller.abort(), 50)
          }
          const result = await original(options).catch(async error => {
            await window.rejected(error.name)
            throw error
          })
          const data = result.response.authenticatorData ?? result.response.getAuthenticatorData()
          const pk = options.publicKey
          await window.recordFlags(method, new Uint8Array(data)[32], pk.rpId ?? pk.rp.id,
            pk.userVerification ?? pk.authenticatorSelection.userVerification)
          return result
        }
      }
    }, mode === 'cancel')
    const cdp = await page.context().newCDPSession(page)
    await cdp.send('WebAuthn.enable')
    const { authenticatorId } = await cdp.send('WebAuthn.addVirtualAuthenticator', {
      options: { protocol: 'ctap2', transport: 'usb', hasResidentKey: true,
        hasUserVerification: true, isUserVerified: true, automaticPresenceSimulation: mode !== 'cancel' }
    })
    assert.match(key, /^(primary|backup|reader)$/)
    const file = '/var/tmp/' + key
    const enroll = mode === 'enroll'
    const assertion = ['canary', 'login', 'reader'].includes(mode)
    if (assertion || ['locked', 'cancel'].includes(mode)) {
      await cdp.send('WebAuthn.addCredential', { authenticatorId, credential: JSON.parse(fs.readFileSync(file)) })
    }
    page.on('dialog', dialog => dialog.accept(key))
    const tokens = []
    page.on('response', response => {
      if (response.url() === tokenUrl) tokens.push(response)
    })
    phase = 'password'
    await page.goto(origin + (mode === 'canary' ? '/realms/master/account/' : '/admin/master/console/'))
    await page.fill('#username', username)
    await page.fill('#password', password)
    const passwordResponse = replica === undefined ? null : page.waitForResponse(r =>
      r.request().method() === 'POST' && r.url().includes('/login-actions/authenticate'))
    await page.click('#kc-login')
    if (passwordResponse) assert.equal(await (await passwordResponse).headerValue('x-fixture-served'), String(replica))
    if (totp) {
      phase = 'totp'
      await page.fill('#otp', totp)
      await page.click('#kc-login')
    }
    if (enroll) {
      phase = 'enroll'
      await page.waitForSelector('#registerWebAuthn')
      await page.waitForLoadState('load')
      await page.click('#registerWebAuthn')
    } else if (assertion || ['locked', 'cancel'].includes(mode)) {
      phase = 'assertion'
      await page.waitForSelector('#authenticateWebAuthnButton')
      await page.waitForLoadState('load')
      assert.equal(await page.locator('#otp, #try-another-way').count(), 0)
      if (['locked', 'cancel'].includes(mode)) {
        const failed = page.waitForResponse(r => r.request().method() === 'POST' &&
          r.url().includes('/login-actions/authenticate'))
        await page.click('#authenticateWebAuthnButton')
        const failure = await failed
        if (replica !== undefined) assert.equal(await failure.headerValue('x-fixture-served'), String(replica))
        assert.deepEqual(rejected, [mode === 'cancel' ? 'AbortError' : 'SecurityError'])
        assert.equal(ceremonies.length, 0)
        assert.ok(!(await page.context().cookies()).some(c => c.name === 'KEYCLOAK_IDENTITY'))
        assert.equal(tokens.length, 0)
        assert.deepEqual(errors, [])
        return { prompt: true }
      }
      await page.click('#authenticateWebAuthnButton')
    }
    phase = 'token'
    const response = tokens.at(0) ?? await page.waitForResponse(r => r.url() === tokenUrl)
    assert.equal(tokens.length, 1)
    phase = 'token response'
    assert.equal(response.status(), 200)
    const { access_token, id_token } = await response.json()
    const claims = JSON.parse(Buffer.from(access_token.split('.')[1], 'base64url'))
    assert.equal(claims.iss, origin + '/realms/master')
    assert.equal(claims.azp, mode === 'canary' ? 'account-console' : 'security-admin-console')
    phase = 'UV'
    let assertedKey
    if (enroll || assertion) {
      assert.deepEqual(ceremonies, [[enroll ? 'create' : 'get', 5, 'admin.lan.test', 'required']])
      const { credentials } = await cdp.send('WebAuthn.getCredentials', { authenticatorId })
      assert.equal(credentials.length, 1)
      assert.equal(credentials[0].rpId, 'admin.lan.test')
      assertedKey = credentials[0].credentialId
      fs.writeFileSync(file, JSON.stringify(credentials[0]), { mode: 0o600 })
    }
    phase = 'admin'
    const identity = JSON.parse(Buffer.from(id_token.split('.')[1], 'base64url'))
    assert.equal(identity.sid, claims.sid)
    assert.equal(identity.iss, claims.iss)
    const result = { session: identity.sid, user: identity.sub, amr: claims.amr ?? null,
      idAmr: identity.amr ?? null, assertedKey, uv: ceremonies.length === 1 }
    if (mode !== 'canary') {
      await page.waitForURL(origin + '/admin/master/console/**')
      if (mode === 'login' || mode === 'reader') {
        phase = 'verified exchange'
        Object.assign(result, await verifyExchange(page, response, access_token, id_token))
        phase = 'replica reads'
        result.reads = await replicaReads(page, access_token, mode === 'reader')
        result.replicas = result.reads.map(r => r.status)
        result.status = result.replicas[0]
      }
      if (mode !== 'login') {
        const path = mode === 'reader' ? '/admin/realms' : master
        const status = await page.evaluate(async ({ path, token }) => (await fetch(path, {
          headers: { Authorization: 'Bearer ' + token }, redirect: 'error', cache: 'no-store', credentials: 'omit'
        })).status, { path, token: access_token })
        if (mode === 'reader') result.list = status
        else result.status = status
      }
    }
    phase = 'console'
    if (mode === 'login') await page.getByRole('link', { name: 'Clients', exact: true }).first().waitFor()
    if (mode === 'reader') await page.getByText(/access denied|no access|forbidden|permission|not authorized/i).first().waitFor()
    phase = 'origin or script'
    assert.deepEqual(errors, [])
    assert.equal(tokens.length, 1)
    if (mode === 'baseline') {
      // The launcher keeps this one synthetic profile open while fresh profiles prove V1–V5.
      console.log(JSON.stringify(result))
      await input.next()
      assert.ok(!page.isClosed())
      return { closed: true }
    }
    return result
  } finally {
    await browser.close()
  }
}

let input
if (require.main === module) {
  input = require('node:readline').createInterface({ input: process.stdin })[Symbol.asyncIterator]()
  input.next().then(({ value }) => exercise(JSON.parse(value)))
    .then(result => console.log(JSON.stringify(result)))
    .catch(error => {
      const line = error.stack?.match(/\/mfa\.cjs:(\d+):/)?.[1]
      console.log(JSON.stringify({ failed: phase + (line ? ' line ' + line : '') }))
    })
}

module.exports = { replicaReads, verifyExchange }
