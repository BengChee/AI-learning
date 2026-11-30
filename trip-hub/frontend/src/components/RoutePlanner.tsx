import { useEffect, useRef, useState, type FormEvent } from 'react'
import type { Place } from '../api/imports'
import { recommendRoutes, type RouteRecommendations } from '../api/transport'

export type RouteSelection = { rank: number; placeIds: number[] }

type Props = {
  tripId: number
  places: Place[]
  selectedRoute?: RouteSelection | null
  onRouteSelect?: (route: RouteSelection | null) => void
}

export default function RoutePlanner(props: Props) {
  // A changed itinerary invalidates both the selection and any in-flight calculation.
  const revision = JSON.stringify(props.places.map(p => [p.id, p.name, p.lat, p.lng, p.day, p.status, p.day_conflict]))
  return <RoutePlannerForm key={`${props.tripId}:${revision}`} {...props} />
}

function RoutePlannerForm({ tripId, places, selectedRoute, onRouteSelect }: Props) {
  const [selectedIds, setSelectedIds] = useState<number[]>([])
  const [startId, setStartId] = useState('')
  const [result, setResult] = useState<RouteRecommendations | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const request = useRef<AbortController | null>(null)
  useEffect(() => () => request.current?.abort(), [])

  const mapped = places.filter(p => p.lat !== null && p.lng !== null)
  const selected = mapped.filter(p => selectedIds.includes(p.id))
  const valid = selected.length >= 2 && selected.length <= 8 && selectedIds.includes(Number(startId))
  const nameById = new Map(places.map(p => [p.id, p.name]))

  function clearResults() {
    setResult(null)
    setError(null)
    onRouteSelect?.(null)
  }

  function togglePlace(id: number) {
    setSelectedIds(current => current.includes(id) ? current.filter(value => value !== id) : [...current, id])
    if (startId === String(id)) setStartId('')
    clearResults()
  }

  async function calculate(event: FormEvent) {
    event.preventDefault()
    if (!valid || busy) return
    const controller = new AbortController()
    request.current = controller
    setBusy(true)
    clearResults()
    try {
      const routes = await recommendRoutes(tripId, selectedIds, Number(startId), controller.signal)
      if (!controller.signal.aborted) setResult(routes)
    } catch (err) {
      if (!controller.signal.aborted) {
        setError(err instanceof Error ? err.message : 'Could not calculate driving routes. Please try again.')
      }
    } finally {
      if (!controller.signal.aborted) setBusy(false)
    }
  }

  return (
    <section id="route-planner" className="panel route-planner" aria-labelledby="route-planner-title" tabIndex={-1}>
      <div className="section-heading">
        <div>
          <h2 id="route-planner-title">Find your best driving route</h2>
          <p className="muted">Choose a start. Compare every visit order. See your top three.</p>
        </div>
      </div>
      <p className="muted" id="route-limitations">
        Visit each selected place once and finish anywhere. Estimates exclude live traffic, opening hours
        and time at stops. Day assignments are ignored; your itinerary will not be changed.
      </p>
      {mapped.length < 2 ? (
        <p className="empty-state">Add at least two mapped places in your itinerary to compare driving routes.</p>
      ) : (
        <form onSubmit={calculate} aria-describedby="route-limitations">
          <fieldset className="route-place-picker" disabled={busy}>
            <legend>Select places (2–8)</legend>
            <div className="route-place-grid">
              {places.map(place => {
                const located = place.lat !== null && place.lng !== null
                const checked = selectedIds.includes(place.id)
                return (
                  <label key={place.id} className="route-place-option">
                    <input
                      type="checkbox" checked={checked}
                      disabled={!located || (!checked && selectedIds.length >= 8)}
                      onChange={() => togglePlace(place.id)}
                    />
                    <span>
                      {place.name}
                      {!located && <small>No map location</small>}
                      {located && place.status !== 'ok' && <small>Location needs review</small>}
                    </span>
                  </label>
                )
              })}
            </div>
          </fieldset>
          <div className="route-controls">
            <label>
              Starting place
              <select value={startId} required disabled={busy || selected.length === 0} onChange={event => {
                setStartId(event.target.value)
                clearResults()
              }}>
                <option value="">Choose a selected place</option>
                {selected.map(place => <option key={place.id} value={place.id}>{place.name}</option>)}
              </select>
            </label>
            <button type="submit" disabled={!valid || busy}>{busy ? 'Comparing routes...' : 'Find top 3 routes'}</button>
          </div>
          <p className="muted">{selected.length} of 8 places selected. Choose places for one outing.</p>
          {selected.some(p => p.status !== 'ok' || p.day_conflict) && (
            <p className="notice warning">Some selected places need review. Check their locations and days before relying on these routes.</p>
          )}
        </form>
      )}
      <div role="status" aria-live="polite">
        {busy && <p className="notice">Calculating driving times and comparing visit orders. This can take up to a minute.</p>}
        {result && <p className="notice">
          Compared {result.orders_evaluated.toLocaleString()} visit orders; {result.feasible_orders.toLocaleString()} feasible.
          {' '}Showing {result.routes.length} {result.routes.length === 1 ? 'route' : 'routes'}, ranked by estimated driving time.
          {selectedRoute && <> Route {selectedRoute.rank} selected. <a href="#transport">View Getting around</a>.</>}
        </p>}
      </div>
      {error && <p role="alert">{error}</p>}
      {result?.approximate && (
        <p className="notice warning">
          Rankings include straight-line estimates because some road-routing requests failed.
          These estimates may not follow drivable roads or identify the actual fastest route. Try again when routing is available.
        </p>
      )}
      {result && result.routes.length === 0 && (
        <p className="empty-state">No driving route connects all selected places from this start. Try a different start or selection.</p>
      )}
      {result && result.routes.length > 0 && (
        <ol className="route-results" aria-label="Recommended driving routes">
          {result.routes.map((route, index) => (
            <li className="route-result" key={route.place_ids.join('-')} data-selected={selectedRoute?.rank === index + 1}>
              <h3>Route {index + 1}{index === 0 ? ' - Fastest estimate' : ''}</h3>
              <dl className="route-metrics">
                <div><dt>Driving time</dt><dd>{Math.ceil(route.duration_s / 60)} min</dd></div>
                <div><dt>Distance</dt><dd>{(route.distance_m / 1000).toFixed(1)} km</dd></div>
              </dl>
              <ol className="route-stops" aria-label={`Route ${index + 1} stops`}>
                {route.place_ids.map(id => <li key={id}>{nameById.get(id)}</li>)}
              </ol>
              {route.approximate && <p className="notice warning">Includes approximate legs</p>}
              <button
                type="button" className="secondary"
                aria-pressed={selectedRoute?.rank === index + 1}
                onClick={() => {
                  if (selectedRoute?.rank !== index + 1) {
                    onRouteSelect?.({ rank: index + 1, placeIds: route.place_ids })
                  }
                }}
              >
                Show transport for Route {index + 1}
              </button>
            </li>
          ))}
        </ol>
      )}
    </section>
  )
}
