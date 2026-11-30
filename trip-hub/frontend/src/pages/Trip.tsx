import { useState } from 'react'
import type { Place } from '../api/imports'
import type { Trip as TripType } from '../api/trips'
import GettingAround from '../components/GettingAround'
import RoutePlanner, { type RouteSelection } from '../components/RoutePlanner'
import TripMap from '../components/TripMap'
import Bookings from './Bookings'
import Expenses from './Expenses'
import Import from './Import'
import Runs from './Runs'

export default function Trip({ trip }: { trip: TripType }) {
  // Lifting state up: Import owns the place list and reports changes so the map stays in sync.
  const [places, setPlaces] = useState<Place[]>([])
  const [runVersion, setRunVersion] = useState(0)
  const [bookingVersion, setBookingVersion] = useState(0)
  const [selection, setSelection] = useState<{
    tripId: number; places: Place[]; route: RouteSelection
  } | null>(null)
  const activeRoute = selection?.tripId === trip.id && selection.places === places ? selection.route : null
  const reviewCount = places.filter((p) => p.status !== 'ok' || p.day_conflict).length
  // Remount transport when its inputs change so old legs never appear under a new route.
  const transportKey = JSON.stringify([trip.id, places.map(p => [p.id, p.lat, p.lng, p.day]), activeRoute])

  return (
    <>
      <nav className="workspace-nav" aria-label="Trip sections">
        <a href="#itinerary">Itinerary</a>
        <a href="#trip-map">Map</a>
        <a href="#route-planner">Best routes</a>
        <a href="#transport">Transport</a>
        <a href="#bookings">Bookings</a>
        <a href="#expenses">Expenses</a>
        <a href="#runs">Run history</a>
      </nav>
      <div className="trip-summary" aria-label="Trip overview">
        <p><strong>{places.length}</strong> places collected</p>
        <p><strong>{places.filter((p) => p.lat !== null && p.lng !== null).length}</strong> on the map</p>
        <p className={reviewCount > 0 ? 'review-count' : undefined}><strong>{reviewCount}</strong> to review</p>
      </div>
      <div className="trip-planning-grid">
        <Import trip={trip} onPlacesChange={setPlaces} onImported={() => setRunVersion(n => n + 1)} />
        <section id="trip-map" className="panel map-panel" aria-labelledby="map-title" tabIndex={-1}>
          <div className="section-heading">
            <div><h2 id="map-title">Places on the map</h2><p className="muted">A little perspective on your plans.</p></div>
          </div>
          <TripMap places={places} />
          <p className="map-help">Select a marker for details. Dashed rings mark places that need attention.</p>
        </section>
      </div>
      <RoutePlanner
        tripId={trip.id} places={places} selectedRoute={activeRoute}
        onRouteSelect={route => setSelection(route ? { tripId: trip.id, places, route } : null)}
      />
      <section id="transport" className="transport-section" aria-label="Getting around" tabIndex={-1}>
        {activeRoute && (
          <div className="form-actions">
            <button type="button" className="secondary" onClick={() => setSelection(null)}>Use itinerary order</button>
          </div>
        )}
        <GettingAround key={transportKey} tripId={trip.id} places={places} route={activeRoute} />
      </section>
      <div className="trip-details">
        <Bookings trip={trip} onChanged={() => setBookingVersion(n => n + 1)} />
        <Expenses trip={trip} bookingVersion={bookingVersion} />
      </div>
      <Runs key={`${trip.id}-${runVersion}`} tripId={trip.id} />
    </>
  )
}
