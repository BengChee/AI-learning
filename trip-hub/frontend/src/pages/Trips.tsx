import { useEffect, useState, type FormEvent } from 'react'
import { createTrip, deleteTrip, listTrips, type Trip } from '../api/trips'

export default function Trips({
  onSelect, selectedId, onDeleted,
}: {
  onSelect?: (trip: Trip) => void
  selectedId?: number
  onDeleted?: (id: number) => void
}) {
  // State is data React remembers between renders; calling a setter re-renders the component.
  const [trips, setTrips] = useState<Trip[]>([])
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)

  // A controlled input: React state is the single source of truth for what the field shows.
  const [name, setName] = useState('')
  const [region, setRegion] = useState('')
  const [currency, setCurrency] = useState('USD')

  // useEffect with [] runs once after the first render: the right place for initial data loading.
  useEffect(() => {
    listTrips()
      .then(setTrips)
      .catch(() => setError('Could not load trips'))
      .finally(() => setLoading(false))
  }, [])

  async function handleSubmit(event: FormEvent) {
    event.preventDefault() // stop the browser's default full-page form submit
    setSaving(true)
    try {
      const trip = await createTrip({
        name,
        region: region || undefined,
        home_currency: currency.toUpperCase(),
      })
      // Never mutate state directly: build a new array so React notices the change.
      setTrips((current) => [trip, ...current])
      setName('')
      setRegion('')
      setError(null)
    } catch {
      setError('Could not create trip (check the name and 3-letter currency)')
    } finally {
      setSaving(false)
    }
  }

  async function handleDelete(id: number) {
    try {
      await deleteTrip(id)
      setTrips((current) => current.filter((t) => t.id !== id))
      onDeleted?.(id)
    } catch {
      setError('Could not delete trip')
    }
  }

  return (
    <section id="trips" className="trip-library" aria-labelledby="trips-title">
      <div className="section-heading">
        <h2 id="trips-title">Your trips</h2>
        {!loading && <span className="count-badge" aria-label={`${trips.length} trips`}>{trips.length}</span>}
      </div>
      {error && <p role="alert">{error}</p>}
      {loading && <p className="muted" role="status">Loading your trips...</p>}
      {!loading && trips.length === 0 && !error && <p className="empty-state">No trips yet.</p>}
      {trips.length > 0 && (
        <ul className="trip-list">
          {trips.map((trip) => (
            <li key={trip.id} className="trip-card" data-selected={selectedId === trip.id}>
              <button className="trip-choice" aria-label={`Open ${trip.name}`} aria-current={selectedId === trip.id ? 'true' : undefined} onClick={() => onSelect?.(trip)}>
                <strong>{trip.name}</strong>
                <span>{trip.region || 'Destination to be decided'} / {trip.home_currency}</span>
              </button>
              <button className="quiet danger trip-delete" aria-label={`Delete ${trip.name}`} onClick={() => handleDelete(trip.id)}>
                <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" aria-hidden="true">
                  <path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13M10 10v7m4-7v7" />
                </svg>
              </button>
            </li>
          ))}
        </ul>
      )}
      <form className="new-trip" onSubmit={handleSubmit}>
        <div><h3>Somewhere new?</h3><p className="muted">Give your next adventure a home.</p></div>
        <label>
          Name
          <input id="trip-name" placeholder="e.g. Kyoto in spring" value={name} onChange={(e) => setName(e.target.value)} required />
        </label>
        <div className="short-fields">
        <label>
          Region
          <input placeholder="e.g. Japan" value={region} onChange={(e) => setRegion(e.target.value)} />
        </label>
        <label>
          Currency
          <input
            value={currency}
            onChange={(e) => setCurrency(e.target.value)}
            maxLength={3}
            required
          />
        </label>
        </div>
        <button type="submit" disabled={saving}>{saving ? 'Adding trip...' : 'Add trip'}</button>
      </form>
    </section>
  )
}
