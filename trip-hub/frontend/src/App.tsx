import { useEffect, useState } from 'react'
import './App.css'
import TripPage from './pages/Trip'
import Trips from './pages/Trips'
import type { Trip } from './api/trips'

const API_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

type ApiStatus = 'checking' | 'ok' | 'down'

function App() {
  // useState holds a value React remembers between renders; changing it re-renders the UI.
  const [status, setStatus] = useState<ApiStatus>('checking')
  // Lifting state up: App owns the selected trip so sibling pages can share it.
  const [selected, setSelected] = useState<Trip | null>(null)

  // useEffect runs after the first render, which is the right place to fetch data.
  useEffect(() => {
    fetch(`${API_URL}/health`)
      .then((res) => setStatus(res.ok ? 'ok' : 'down'))
      .catch(() => setStatus('down'))
  }, [])

  return (
    <>
      <a className="skip-link" href="#workspace">Skip to workspace</a>
      <header className="app-header">
        <div className="brand">
          <svg viewBox="0 0 32 32" fill="none" aria-hidden="true">
            <circle cx="16" cy="16" r="14" stroke="currentColor" strokeWidth="1.5" />
            <path d="m21 10-3 9-7 3 3-9 7-3Z" fill="currentColor" />
            <circle cx="16" cy="16" r="2" fill="white" />
          </svg>
          Trip Hub
        </div>
        <nav aria-label="Main navigation">
          <a href="#trips">Your trips</a>
          <a href="#workspace">Workspace</a>
        </nav>
        <p className="connection-status" data-status={status} role="status">
          {status === 'ok' ? 'API connected' : status === 'down' ? 'API unavailable' : 'Connecting to API...'}
        </p>
      </header>
      <div className="app-layout">
        <aside className="trip-sidebar" aria-label="Trip library">
          <Trips
            onSelect={setSelected}
            selectedId={selected?.id}
            onDeleted={(id) => setSelected((current) => current?.id === id ? null : current)}
          />
        </aside>
        <main id="workspace" className="workspace" tabIndex={-1}>
          <div className="workspace-heading">
            <p className="eyebrow">{selected ? 'Your trip workspace' : 'Less scattered. More together.'}</p>
            <h1>{selected?.name ?? 'Your plans, all together.'}</h1>
            <p className="muted">
              {selected
                ? `${selected.region || 'Your next adventure'} / ${selected.home_currency} home currency`
                : 'Bring your itinerary, places and travel details into one thoughtful little workspace.'}
            </p>
          </div>
          {selected ? <TripPage key={selected.id} trip={selected} /> : (
            <>
              <section className="panel welcome-panel" aria-labelledby="welcome-title">
                <div className="welcome-copy">
                  <p className="eyebrow">Start with a destination</p>
                  <h2 id="welcome-title">A place for every plan.</h2>
                  <p>Open a trip from your library, or create one. Then turn scattered notes into places you can explore.</p>
                  <a className="button-link" href="#trip-name">Plan a new trip <span aria-hidden="true">+</span></a>
                </div>
                <svg className="journey-art" viewBox="0 0 320 280" fill="none" aria-hidden="true">
                  <path d="m34 47 74-18 99 24 79-17v191l-78 22-100-28-74 19V47Z" fill="#f9faf5" stroke="#b2c3b3" />
                  <path d="M108 29v192m99-168 1 196" stroke="#c7d5c5" />
                  <path d="M45 180c45-32 7-85 66-68s53 76 87 27 39-35 74-50" stroke="#93ad93" strokeWidth="14" opacity=".3" />
                  <path d="M75 175c-1-58 48-92 88-57s47 14 83-47" stroke="currentColor" strokeWidth="2" strokeDasharray="5 7" />
                  <circle cx="75" cy="175" r="9" fill="currentColor" />
                  <circle cx="164" cy="119" r="7" fill="#b9763d" />
                  <path d="M246 43c-12 0-20 9-20 20 0 14 20 33 20 33s20-19 20-33c0-11-8-20-20-20Z" fill="currentColor" />
                  <circle cx="246" cy="63" r="6" fill="white" />
                </svg>
              </section>
              <ol className="planning-steps" aria-label="How Trip Hub works">
                <li><span className="step-number">01</span><strong>Bring your ideas</strong><p>Paste notes, lists or itineraries from different sources.</p></li>
                <li><span className="step-number">02</span><strong>Find your bearings</strong><p>Review suggested places and see how your days fit on the map.</p></li>
                <li><span className="step-number">03</span><strong>Keep the details close</strong><p>Organize confirmations and keep an eye on your expenses.</p></li>
              </ol>
            </>
          )}
        </main>
      </div>
    </>
  )
}

export default App
