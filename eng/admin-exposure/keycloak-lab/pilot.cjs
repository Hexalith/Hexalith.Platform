// Fixed disposable origin. Never submit the login form or save browser state.
const { chromium } = require('/playwright-core')
const assert = require('node:assert/strict')
const fs = require('node:fs')
const origin = process.argv[2] === '--shared-edge' ? 'https://admin.lan.test' : 'https://admin.lan.test:9443'

async function pilot() {
  const db = process.env.HOME + '/.local/share/pki/nssdb'
  fs.cpSync('/nss', db, { recursive: true })
  for (const file of fs.readdirSync(db)) fs.chmodSync(db + '/' + file, 0o600)
  const browser = await chromium.launch({
    // Use the image's newer NSS library to read current certutil trust records.
    env: { ...process.env, LD_LIBRARY_PATH: '/ms-playwright/firefox-1522/firefox' },
    executablePath: '/ms-playwright/chromium_headless_shell-1223/chrome-headless-shell-linux64/chrome-headless-shell',
    args: ['--no-proxy-server']
  })
  try {
    const page = await browser.newPage()
    const errors = []
    const paths = new Set()
    page.on('pageerror', () => errors.push('script'))
    page.on('console', message => {
      if (message.type() === 'error') errors.push('console')
    })
    page.on('request', request => {
      const url = new URL(request.url())
      if (url.origin !== origin) errors.push('off-origin')
      paths.add(url.pathname)
    })
    page.on('response', response => {
      if (response.status() >= 400) errors.push('HTTP')
    })
    await page.goto(origin, { waitUntil: 'commit', timeout: 15000 })
    const form = page.locator('#kc-form-login')
    await form.waitFor({ state: 'visible', timeout: 15000 })
    const destination = new URL(page.url())
    assert.equal(destination.origin, origin)
    assert.equal(destination.pathname, '/realms/master/protocol/openid-connect/auth')
    assert.equal(destination.searchParams.get('redirect_uri'), origin + '/admin/master/console/')
    assert.equal(new URL(await form.getAttribute('action')).origin, origin)
    assert(paths.has('/admin/master/console/'))
    assert.deepEqual(errors, [])
    console.log('Private login form visible, all browser requests on origin, zero page errors')
  } finally {
    await browser.close()
  }
}

pilot().catch(error => {
  console.error(error.name)
  process.exitCode = 1
})
