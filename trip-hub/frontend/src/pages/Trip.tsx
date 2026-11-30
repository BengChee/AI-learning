import { useEffect, useState } from 'react'
import type { Place } from '../api/imports'
import { listLegs, type Leg } from '../api/transport'
import type { Trip as TripType } from '../api/trips'
import Legs from '../components/Legs'
import RoutePlanner from '../components/RoutePlanner'
import TripMap from '../components/TripMap'
import Bookings from './Bookings'
import Expenses from './Expenses'
import Import from './Import'

export default function Trip({ trip }: { trip: TripType }) {
  // Lifting state up: Import owns the place list and reports changes so the map stays in sync.
  const [places, setPlaces] = useState<Place[]>([])
  const [legs, setLegs] = useState<Leg[]>([])
  const [legsError, setLegsError] = useState<string | null>(null)

  // Derive during render: with fewer than two located places there are no legs to show.
  const canRoute = places.filter((p) => p.lat !== null).length >= 2
  const reviewCount = places.filter((p) => p.status !== 'ok' || p.day_conflict).length

  // Refetch the legs whenever the places change (an import, a resolved ambiguity or a delete).
  useEffect(() => {
    if (!canRoute) return
    listLegs(trip.id)
      .then((result) => {
        setLegs(result)
        setLegsError(null)
      })
      .catch(() => {
        setLegs([])
        setLegsError('Could not load transport options')
      })
  }, [trip.id, places, canRoute])

  return (
    <>
      <nav className="workspace-nav" aria-label="Trip sections">
        <a href="#itinerary">Itinerary</a>
        <a href="#trip-map">Map</a>
        <a href="#route-planner">Best routes</a>
        <a href="#transport">Transport</a>
        <a href="#bookings">Bookings</a>
        <a href="#expenses">Expenses</a>
      </nav>
      <div className="trip-summary" aria-label="Trip overview">
        <p><strong>{places.length}</strong> places collected</p>
        <p><strong>{places.filter((p) => p.lat !== null && p.lng !== null).length}</strong> on the map</p>
        <p className={reviewCount > 0 ? 'review-count' : undefined}><strong>{reviewCount}</strong> to review</p>
      </div>
      <div className="trip-planning-grid">
        <Import trip={trip} onPlacesChange={setPlaces} />
        <section id="trip-map" className="panel map-panel" aria-labelledby="map-title" tabIndex={-1}>
          <div className="section-heading">
            <div><h2 id="map-title">Places on the map</h2><p className="muted">A little perspective on your plans.</p></div>
          </div>
          <TripMap places={places} />
          <p className="map-help">Select a marker for details. Dashed rings mark places that need attention.</p>
        </section>
      </div>
      <RoutePlanner tripId={trip.id} places={places} />
      <div id="transport" className="transport-section" tabIndex={-1}>
        {canRoute && legsError && <p role="alert">{legsError}</p>}
        <Legs places={places} legs={canRoute ? legs : []} />
        {(!canRoute || legs.length === 0) && (
          <section className="panel">
            <h2>Getting around</h2>
            <p className="muted">{canRoute ? 'Transport options will appear here when available.' : 'Add at least two mapped places to compare transport options.'}</p>
          </section>
        )}
      </div>
      <div className="trip-details">
        <Bookings trip={trip} />
        <Expenses trip={trip} />
      </div>
    </>
  )
}
