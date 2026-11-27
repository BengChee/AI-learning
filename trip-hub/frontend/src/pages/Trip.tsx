import { useEffect, useState } from 'react'
import type { Place } from '../api/imports'
import { listLegs, type Leg } from '../api/transport'
import type { Trip as TripType } from '../api/trips'
import Legs from '../components/Legs'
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
        setLegsError('Could not load transport options (is ORS_API_KEY set?)')
      })
  }, [trip.id, places, canRoute])

  return (
    <>
      <TripMap places={places} />
      {canRoute && legsError && <p role="alert">{legsError}</p>}
      <Legs places={places} legs={canRoute ? legs : []} />
      <Import trip={trip} onPlacesChange={setPlaces} />
      <Bookings trip={trip} />
      <Expenses trip={trip} />
    </>
  )
}
