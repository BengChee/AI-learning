import { useEffect, useState } from 'react'
import type { Place } from '../api/imports'
import { listLegs, type Leg } from '../api/transport'
import Legs from './Legs'
import type { RouteSelection } from './RoutePlanner'

type TransportState =
  | { status: 'loading' }
  | { status: 'ready'; legs: Leg[] }
  | { status: 'error'; message: string }

export default function GettingAround({
  tripId, places, route,
}: {
  tripId: number
  places: Place[]
  route: RouteSelection | null
}) {
  const [state, setState] = useState<TransportState>({ status: 'loading' })
  const [attempt, setAttempt] = useState(0)
  const canRoute = places.filter(p => p.lat !== null && p.lng !== null).length >= 2
  const description = route
    ? `Following Route ${route.rank}. Transport is recommended for each leg; route rankings remain driving-only. Costs are estimates in USD.`
    : 'Following your itinerary order. Costs are estimates in USD.'

  useEffect(() => {
    if (!canRoute) return
    const controller = new AbortController()
    listLegs(tripId, route?.placeIds, controller.signal)
      .then(legs => {
        if (!controller.signal.aborted) setState({ status: 'ready', legs })
      })
      .catch(err => {
        if (!controller.signal.aborted) {
          setState({
            status: 'error',
            message: err instanceof Error ? err.message : 'Could not load transport options. Please try again.',
          })
        }
      })
    return () => controller.abort()
  }, [tripId, route, canRoute, attempt])

  if (canRoute && state.status === 'ready' && state.legs.length > 0) {
    return <Legs places={places} legs={state.legs} description={description} />
  }

  return (
    <section className="panel">
      <div className="section-heading">
        <div><h2>Getting around</h2><p className="muted">{description}</p></div>
      </div>
      {!canRoute ? (
        <p className="muted">Add at least two mapped places to compare transport options.</p>
      ) : state.status === 'loading' ? (
        <p className="notice" role="status">Loading transport options...</p>
      ) : state.status === 'error' ? (
        <>
          <p role="alert">{state.message}</p>
          <button type="button" className="secondary" onClick={() => {
            setState({ status: 'loading' })
            setAttempt(value => value + 1)
          }}>Retry transport</button>
        </>
      ) : (
        <p className="muted">No transport options are available for this order.</p>
      )}
    </section>
  )
}
