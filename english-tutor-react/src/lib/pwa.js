const DISMISS_KEY = 'pwa-install-dismissed'
const HOMESCREEN_DISMISS_KEY = 'pwa-homescreen-dismissed'

// Chrome's WebAPK shell targets API 33 through milestone 159. The API 35
// shell merged to Chrome main on 18 Nov 2026 and is in the Chrome 160
// branch, cut 30 Nov 2026. Play Protect warns when targetSdk is more than
// two API levels behind the phone, so API 33 is blocked on Android 16
// (API 36). Samsung Internet mints its own older package. The web manifest
// cannot set targetSdk.
const CHROME_WEBAPK_API35_MAJOR = 160

export function isStandaloneDisplay() {
  if (typeof window === 'undefined') return false
  return (
    window.matchMedia('(display-mode: standalone)').matches ||
    window.matchMedia('(display-mode: minimal-ui)').matches ||
    Boolean(window.navigator.standalone)
  )
}

export function isIosDevice() {
  if (typeof navigator === 'undefined') return false
  const ua = navigator.userAgent || ''
  const iOS = /iphone|ipad|ipod/i.test(ua)
  const iPadOs = navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1
  return iOS || iPadOs
}

export function wasInstallDismissed() {
  try {
    return localStorage.getItem(DISMISS_KEY) === '1'
  } catch {
    return false
  }
}

export function dismissInstallPrompt() {
  try {
    localStorage.setItem(DISMISS_KEY, '1')
  } catch {
    /* ignore quota / private mode */
  }
}

export function wasHomescreenDismissed() {
  try {
    return localStorage.getItem(HOMESCREEN_DISMISS_KEY) === '1'
  } catch {
    return false
  }
}

export function dismissHomescreenPrompt() {
  try {
    localStorage.setItem(HOMESCREEN_DISMISS_KEY, '1')
  } catch {
    /* ignore quota / private mode */
  }
}

function isAndroidClient(platform, ua) {
  return platform === 'Android' || /Android/i.test(ua)
}

function androidReleaseMajor(platformVersion, ua) {
  if (platformVersion) {
    const major = Number.parseInt(platformVersion, 10)
    if (Number.isFinite(major)) return major
  }
  // Chrome's public UA freezes the Android release at "Android 10; K".
  if (/Android 10; K\b/.test(ua)) return null
  const match = /Android (\d+)/.exec(ua)
  if (!match) return null
  const major = Number.parseInt(match[1], 10)
  return Number.isFinite(major) ? major : null
}

function chromiumMajorFromBrands(list) {
  if (!Array.isArray(list)) return null
  const brand = list.find((entry) =>
    /^(Chromium|Google Chrome|Microsoft Edge)$/i.test(entry?.brand || ''),
  )
  if (!brand?.version) return null
  const major = Number.parseInt(brand.version, 10)
  return Number.isFinite(major) ? major : null
}

function chromiumMajorFromUa(ua) {
  if (/SamsungBrowser/i.test(ua)) return null
  const edge = /EdgA\/(\d+)/.exec(ua) || /Edg\/(\d+)/.exec(ua)
  if (edge) return Number.parseInt(edge[1], 10)
  if (/OPR\/|Opera/i.test(ua)) return null
  const chrome = /Chrome\/(\d+)/.exec(ua)
  if (!chrome) return null
  const major = Number.parseInt(chrome[1], 10)
  return Number.isFinite(major) ? major : null
}

export function pwaInstallPath({
  ua = '',
  platform = '',
  platformVersion = '',
  chromiumMajor = null,
} = {}) {
  if (!isAndroidClient(platform, ua)) return 'webapk'
  if (/SamsungBrowser/i.test(ua)) return 'homescreen'

  const release = androidReleaseMajor(platformVersion, ua)
  if (release == null || release < 16) return 'webapk'

  const major = chromiumMajor ?? chromiumMajorFromUa(ua)
  if (major != null && major >= CHROME_WEBAPK_API35_MAJOR) return 'webapk'
  return 'homescreen'
}

export async function readClientInstallFacts() {
  const ua = typeof navigator === 'undefined' ? '' : navigator.userAgent || ''
  const uaData = typeof navigator === 'undefined' ? undefined : navigator.userAgentData
  const platform = uaData?.platform || ''
  let platformVersion = ''
  let chromiumMajor = null
  if (uaData?.getHighEntropyValues) {
    try {
      const hints = await uaData.getHighEntropyValues(['platformVersion', 'fullVersionList'])
      platformVersion = hints.platformVersion || ''
      chromiumMajor = chromiumMajorFromBrands(hints.fullVersionList)
    } catch {
      /* keep the UA fallback inside pwaInstallPath */
    }
  }
  return { ua, platform, platformVersion, chromiumMajor }
}

export function isSamsungInternet(ua = '') {
  return /SamsungBrowser/i.test(ua)
}

// Samsung Internet on a Samsung phone installs a WebAPK from Samsung's own
// packager. Play Protect blocks that package. A home-screen action in
// Samsung Internet still uses it. Chrome on the same phone does not.
export function chromeIntentUrl(pageUrl) {
  const url = new URL(pageUrl)
  const scheme = url.protocol.replace(':', '')
  const fallback = encodeURIComponent('https://play.google.com/store/apps/details?id=com.android.chrome')
  return `intent://${url.host}${url.pathname}${url.search}#Intent;scheme=${scheme};package=com.android.chrome;S.browser_fallback_url=${fallback};end`
}

export function homescreenInstallInstructions(ua = '') {
  if (isSamsungInternet(ua)) {
    return 'Samsung Internet’s install package is blocked on this phone. Open this page in Chrome, then install.'
  }
  return 'Android blocks the browser install package on this phone. Open the browser menu and choose Create shortcut or Add to Home screen.'
}

export function markStandaloneClass() {
  if (typeof document === 'undefined') return
  document.documentElement.classList.toggle('is-standalone', isStandaloneDisplay())
}
