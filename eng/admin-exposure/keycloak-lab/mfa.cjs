// Runs only inside the disposable pilot. Each ceremony gets a new Chromium profile.
const { chromium } = require('/playwright-core')
const assert = require('node:assert/strict')
const fs = require('node:fs')
const origin = 'https://admin.lan.test'
let phase = 'launch'

async function exercise({ username, password, totp, mode, key }) {
  const db = '/var/tmp/.local/share/pki/nssdb'
  if (!fs.existsSync(db)) {
    fs.cpSync('/nss', db, { recursive: true })
    for (const file of fs.readdirSync(db)) fs.chmodSync(db + '/' + file, 0o600)
  }
  const browser = await chromium.launch({
    env: { ...process.env, LD_LIBRARY_PATH: '/ms-playwright/firefox-1522/firefox' },
    executablePath: '/ms-playwright/chromium_headless_shell-1223/chrome-headless-shell-linux64/chrome-headless-shell',
    args: ['--no-proxy-server']
  })
  try {
    const page = await browser.newPage()
    page.setDefaultTimeout(10000)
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
      if (response.url() === origin + '/realms/master/protocol/openid-connect/token') tokens.push(response)
    })
    phase = 'password'
    await page.goto(origin + (mode === 'canary' ? '/realms/master/account/' : '/admin/master/console/'))
    await page.fill('#username', username)
    await page.fill('#password', password)
    await page.click('#kc-login')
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
        await failed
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
    const response = tokens[0] ?? await page.waitForResponse(r => r.url().endsWith('/openid-connect/token'))
    phase = 'token response'
    assert.equal(response.status(), 200)
    const { access_token, id_token } = await response.json()
    const claims = JSON.parse(Buffer.from(access_token.split('.')[1], 'base64url'))
    assert.equal(claims.iss, origin + '/realms/master')
    assert.equal(claims.azp, mode === 'canary' ? 'account-console' : 'security-admin-console')
    phase = 'UV'
    if (enroll || assertion) {
      assert.deepEqual(ceremonies, [[enroll ? 'create' : 'get', 5, 'admin.lan.test', 'required']])
      const { credentials } = await cdp.send('WebAuthn.getCredentials', { authenticatorId })
      assert.equal(credentials.length, 1)
      assert.equal(credentials[0].rpId, 'admin.lan.test')
      fs.writeFileSync(file, JSON.stringify(credentials[0]), { mode: 0o600 })
    }
    phase = 'admin'
    const identity = JSON.parse(Buffer.from(id_token.split('.')[1], 'base64url'))
    assert.equal(identity.sid, claims.sid)
    assert.equal(identity.iss, claims.iss)
    const result = { session: identity.sid, user: identity.sub, amr: claims.amr ?? null,
      idAmr: identity.amr ?? null, uv: ceremonies.length === 1 }
    if (mode !== 'canary') {
      await page.waitForURL(origin + '/admin/master/console/**')
      Object.assign(result, await page.evaluate(async ({ token, reader, witness }) => {
        const headers = { Authorization: 'Bearer ' + token }
        const read = path => fetch(path, { headers, redirect: 'error' })
        const status = (await read('/admin/realms/master')).status
        const start = Date.now()
        const replicas = []
        for (const node of ['0', '1']) {
          const response = await fetch('/admin/realms/master', {
            headers: { ...headers, 'X-Fixture-Node': node }, redirect: 'error', cache: 'no-store'
          })
          if (response.headers.get('X-Fixture-Served') !== node || response.status !== status) {
            throw new Error('inconsistent node read')
          }
          replicas.push(response.status)
        }
        const readWindow = [start, Date.now()]
        if (witness) {
          const update = await fetch('/admin/realms/master', {
            method: 'PUT', headers: { ...headers, 'Content-Type': 'application/json' },
            body: JSON.stringify({ browserFlow: 'browser-admin-webauthn' }), redirect: 'error'
          })
          return { status, replicas, readWindow, update: update.status }
        }
        if (!reader) return { status }
        const list = await read('/admin/realms')
        return { status, replicas, list: list.status }
      }, { token: access_token, reader: mode === 'reader', witness: mode === 'login' }))
    }
    phase = 'console'
    if (mode === 'login') await page.getByRole('link', { name: 'Clients', exact: true }).first().waitFor()
    if (mode === 'reader') await page.getByText(/access denied|no access|forbidden|permission|not authorized/i).first().waitFor()
    phase = 'origin or script'
    assert.deepEqual(errors, [])
    return result
  } finally {
    await browser.close()
  }
}

exercise(JSON.parse(fs.readFileSync(0, 'utf8'))).then(result => console.log(JSON.stringify(result)))
  .catch(() => console.log(JSON.stringify({ failed: phase })))
