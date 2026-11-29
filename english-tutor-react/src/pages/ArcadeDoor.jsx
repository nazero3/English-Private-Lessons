import { useEffect, useState } from 'react'
import { api } from '../lib/api'

export default function ArcadeDoor() {
  const [error, setError] = useState('')

  useEffect(() => {
    let cancel = false
    if (typeof api.openArcade !== 'function') {
      setError('Arcade opens from the live operations desk.')
      return undefined
    }
    api
      .openArcade()
      .then((data) => {
        if (!cancel && data?.url) window.location.assign(data.url)
      })
      .catch((err) => {
        if (!cancel) setError(err.message || 'Could not open the arcade')
      })
    return () => {
      cancel = true
    }
  }, [])

  return (
    <div>
      <header className="teacher-dash__hero">
        <div>
          <h1>Arcade</h1>
          {error ? <p className="error">{error}</p> : <p className="muted">Opening Kinz Arcade…</p>}
        </div>
      </header>
    </div>
  )
}
