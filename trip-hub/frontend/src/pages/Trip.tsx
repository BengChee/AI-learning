import { useState } from 'react'
import type { Place } from '../api/imports'
import type { Trip as TripType } from '../api/trips'
import TripMap from '../components/TripMap'
import Import from './Import'

export default function Trip({ trip }: { trip: TripType }) {
  // Lifting state up: Import owns the place list and reports changes so the map stays in sync.
  const [places, setPlaces] = useState<Place[]>([])

  return (
    <>
      <TripMap places={places} />
      <Import trip={trip} onPlacesChange={setPlaces} />
    </>
  )
}
