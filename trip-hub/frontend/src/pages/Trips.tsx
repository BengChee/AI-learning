import { useEffect, useState, type FormEvent } from 'react'
import { createTrip, deleteTrip, listTrips, type Trip } from '../api/trips'

export default function Trips({ onSelect }: { onSelect?: (trip: Trip) => void }) {
  // State is data React remembers between renders; calling a setter re-renders the component.
  const [trips, setTrips] = useState<Trip[]>([])
  const [error, setError] = useState<string | null>(null)

  // A controlled input: React state is the single source of truth for what the field shows.
  const [name, setName] = useState('')
  const [region, setRegion] = useState('')
  const [currency, setCurrency] = useState('USD')

  // useEffect with [] runs once after the first render: the right place for initial data loading.
  useEffect(() => {
    listTrips()
      .then(setTrips)
      .catch(() => setError('Could not load trips'))
  }, [])

  async function handleSubmit(event: FormEvent) {
    event.preventDefault() // stop the browser's default full-page form submit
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
    }
  }

  async function handleDelete(id: number) {
    try {
      await deleteTrip(id)
      setTrips((current) => current.filter((t) => t.id !== id))
    } catch {
      setError('Could not delete trip')
    }
  }

  return (
    <section>
      <h2>Trips</h2>
      <form onSubmit={handleSubmit}>
        <label>
          Name
          <input value={name} onChange={(e) => setName(e.target.value)} required />
        </label>
        <label>
          Region
          <input value={region} onChange={(e) => setRegion(e.target.value)} />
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
        <button type="submit">Add trip</button>
      </form>

      {error && <p role="alert">{error}</p>}

      <ul>
        {trips.map((trip) => (
          <li key={trip.id}>
            {trip.name}
            {trip.region ? ` (${trip.region})` : ''} · {trip.home_currency}{' '}
            <button onClick={() => onSelect?.(trip)}>Open {trip.name}</button>{' '}
            <button onClick={() => handleDelete(trip.id)}>Delete {trip.name}</button>
          </li>
        ))}
      </ul>
      {trips.length === 0 && !error && <p>No trips yet.</p>}
    </section>
  )
}
