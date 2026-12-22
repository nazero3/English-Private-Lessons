import assert from 'node:assert/strict'
import { describe, it } from 'node:test'
import { chromeIntentUrl, homescreenInstallInstructions, pwaInstallPath } from './pwa.js'

const chrome158 =
  'Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Mobile Safari/537.36'
const samsung16 =
  'Mozilla/5.0 (Linux; Android 16; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) SamsungBrowser/28.0 Chrome/130.0.0.0 Mobile Safari/537.36'

describe('pwaInstallPath', () => {
  it('keeps desktop installs on the browser package', () => {
    assert.equal(pwaInstallPath({ ua: 'Mozilla/5.0 Chrome/158.0.0.0', platform: 'Linux' }), 'webapk')
  })

  it('keeps Android 15 on the browser package', () => {
    assert.equal(
      pwaInstallPath({ ua: chrome158, platform: 'Android', platformVersion: '15.0.0', chromiumMajor: 158 }),
      'webapk',
    )
  })

  it('sends Android 16 Chrome 159 to the home-screen shortcut', () => {
    assert.equal(
      pwaInstallPath({ ua: chrome158, platform: 'Android', platformVersion: '16.0.0', chromiumMajor: 159 }),
      'homescreen',
    )
  })

  it('allows the browser package once Chrome ships the API 35 shell', () => {
    assert.equal(
      pwaInstallPath({ ua: chrome158, platform: 'Android', platformVersion: '16.0.0', chromiumMajor: 160 }),
      'webapk',
    )
  })

  it('does not treat the frozen Android 10 token as Android 16', () => {
    assert.equal(pwaInstallPath({ ua: chrome158, platform: 'Android', chromiumMajor: 158 }), 'webapk')
  })

  it('sends Samsung Internet to the home-screen shortcut', () => {
    assert.equal(pwaInstallPath({ ua: samsung16, platform: 'Android', platformVersion: '16.0.0' }), 'homescreen')
  })

  it('sends Android 16 Edge 158 to the home-screen shortcut', () => {
    const ua =
      'Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Mobile Safari/537.36 EdgA/158.0.0.0'
    assert.equal(pwaInstallPath({ ua, platform: 'Android', platformVersion: '16.0.0' }), 'homescreen')
  })
})

describe('homescreenInstallInstructions', () => {
  it('sends Samsung Internet to Chrome', () => {
    assert.match(homescreenInstallInstructions(samsung16), /Open this page in Chrome/)
    const intent = chromeIntentUrl('https://kinz-teach.cloud/login?as=teacher')
    assert.match(intent, /^intent:\/\/kinz-teach\.cloud\/login\?as=teacher#Intent;scheme=https;package=com\.android\.chrome;/)
  })

  it('names Create shortcut for other browsers', () => {
    assert.match(homescreenInstallInstructions(chrome158), /Create shortcut/)
  })
})
