import { useEffect, useState } from 'react'
import { useRegisterSW } from 'virtual:pwa-register/react'
import {
  dismissHomescreenPrompt,
  dismissInstallPrompt,
  chromeIntentUrl,
  homescreenInstallInstructions,
  isIosDevice,
  isSamsungInternet,
  isStandaloneDisplay,
  markStandaloneClass,
  pwaInstallPath,
  readClientInstallFacts,
  wasHomescreenDismissed,
  wasInstallDismissed,
} from '../lib/pwa'

export default function PwaChrome() {
  const [offline, setOffline] = useState(() =>
    typeof navigator !== 'undefined' ? !navigator.onLine : false,
  )
  const [installEvent, setInstallEvent] = useState(null)
  const [installPath, setInstallPath] = useState(null)
  const [showIosTip] = useState(
    () => !wasInstallDismissed() && !isStandaloneDisplay() && isIosDevice(),
  )
  const [installHidden, setInstallHidden] = useState(() => wasInstallDismissed() || isStandaloneDisplay())
  const [homescreenHidden, setHomescreenHidden] = useState(
    () => wasHomescreenDismissed() || isStandaloneDisplay(),
  )

  const {
    needRefresh: [needRefresh],
    updateServiceWorker,
  } = useRegisterSW({
    immediate: true,
    onRegisteredSW() {
      markStandaloneClass()
    },
  })

  useEffect(() => {
    markStandaloneClass()

    const onOnline = () => setOffline(false)
    const onOffline = () => setOffline(true)
    window.addEventListener('online', onOnline)
    window.addEventListener('offline', onOffline)

    const onInstall = (event) => {
      event.preventDefault()
      setInstallEvent(event)
    }
    window.addEventListener('beforeinstallprompt', onInstall)

    return () => {
      window.removeEventListener('online', onOnline)
      window.removeEventListener('offline', onOffline)
      window.removeEventListener('beforeinstallprompt', onInstall)
    }
  }, [])

  useEffect(() => {
    if (!installEvent) return undefined
    let cancelled = false
    readClientInstallFacts().then((facts) => {
      if (!cancelled) setInstallPath(pwaInstallPath(facts))
    })
    return () => {
      cancelled = true
    }
  }, [installEvent])

  const hideInstall = () => {
    dismissInstallPrompt()
    setInstallHidden(true)
    setInstallEvent(null)
    setInstallPath(null)
  }

  const hideHomescreen = () => {
    dismissHomescreenPrompt()
    setHomescreenHidden(true)
  }

  const installApp = async () => {
    if (!installEvent || installPath !== 'webapk') return
    installEvent.prompt()
    try {
      const choice = await installEvent.userChoice
      if (choice?.outcome === 'accepted') hideInstall()
    } catch {
      hideInstall()
    }
  }

  const showWebApk = installPath === 'webapk' && !installHidden && installEvent
  const showHomescreen = installPath === 'homescreen' && !homescreenHidden

  return (
    <>
      {offline ? (
        <div className="pwa-banner pwa-banner--offline no-print" role="status">
          You’re offline. Opened pages still work; new data needs a connection.
        </div>
      ) : null}

      {needRefresh ? (
        <div className="pwa-banner pwa-banner--update no-print" role="status">
          <span>A new version of Kinz Teacher Platform is ready.</span>
          <button type="button" className="btn" onClick={() => updateServiceWorker(true)}>
            Refresh
          </button>
        </div>
      ) : null}

      {showHomescreen ? (
        <div
          className="pwa-banner pwa-banner--install no-print"
          role="dialog"
          aria-label="Add Kinz Teacher Platform to your home screen"
        >
          <span>{homescreenInstallInstructions(navigator.userAgent)}</span>
          {isSamsungInternet(navigator.userAgent) ? (
            <a className="btn" href={chromeIntentUrl(window.location.href)}>
              Open in Chrome
            </a>
          ) : null}
          <button type="button" className="btn ghost" onClick={hideHomescreen}>
            Not now
          </button>
        </div>
      ) : null}

      {showWebApk || (showIosTip && !installHidden) ? (
        <div className="pwa-install no-print" role="dialog" aria-label="Install Kinz Teacher Platform">
          <div className="pwa-install__copy">
            <strong>Add to your phone</strong>
            <p className="muted">
              {showWebApk
                ? 'Install Kinz Teacher Platform so it opens like an app from your home screen.'
                : 'On iPhone: tap Share, then Add to Home Screen.'}
            </p>
          </div>
          <div className="pwa-install__actions">
            {showWebApk ? (
              <button type="button" className="btn" onClick={installApp}>
                Install
              </button>
            ) : null}
            <button type="button" className="btn ghost" onClick={hideInstall}>
              Not now
            </button>
          </div>
        </div>
      ) : null}
    </>
  )
}
