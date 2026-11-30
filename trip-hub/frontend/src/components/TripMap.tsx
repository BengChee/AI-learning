import { useEffect } from 'react'
import { CircleMarker, MapContainer, Popup, TileLayer, useMap } from 'react-leaflet'
import 'leaflet/dist/leaflet.css'
import type { Place } from '../api/imports'

const DAY_COLORS = ['#225b46', '#ac612d', '#326a91', '#864975', '#796817', '#008080', '#735b4d']
const UNSCHEDULED_COLOR = '#808080'
const FLAGGED_COLOR = '#000000'

function dayColor(day: number | null): string {
  if (day === null) return UNSCHEDULED_COLOR
  return DAY_COLORS[(day - 1 + DAY_COLORS.length) % DAY_COLORS.length]
}

type Located = Place & { lat: number; lng: number }

// A child of MapContainer can reach the map via useMap(); here it re-frames the view when places change.
function FitBounds({ places }: { places: Located[] }) {
  const map = useMap()
  useEffect(() => {
    if (places.length === 0) return
    map.fitBounds(
      places.map((p) => [p.lat, p.lng] as [number, number]),
      { padding: [30, 30], maxZoom: 14 },
    )
  }, [map, places])
  return null
}

export default function TripMap({ places }: { places: Place[] }) {
  // Places that failed geocoding have no coordinates, so they cannot be drawn.
  const located = places.filter((p): p is Located => p.lat !== null && p.lng !== null)
  const days = [...new Set(located.map((p) => p.day))].sort((a, b) => (a ?? Infinity) - (b ?? Infinity))
  const flagged = (p: Place) => p.status !== 'ok' || p.day_conflict

  return (
    <div className="trip-map">
      <MapContainer center={[20, 0]} zoom={2} className="map-canvas" scrollWheelZoom={false} aria-label="Trip map">
        <TileLayer
          url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
          attribution="&copy; OpenStreetMap contributors"
        />
        <FitBounds places={located} />
        {located.map((p) => (
          <CircleMarker
            key={p.id}
            center={[p.lat, p.lng]}
            radius={flagged(p) ? 11 : 8}
            // Flagged places get a larger marker with a thick, dashed black ring so they stand out.
            pathOptions={{
              fillColor: dayColor(p.day),
              fillOpacity: 0.85,
              color: flagged(p) ? FLAGGED_COLOR : '#ffffff',
              weight: flagged(p) ? 4 : 2,
              dashArray: flagged(p) ? '4 3' : undefined,
            }}
          >
            <Popup>
              <strong>{p.name}</strong>
              <br />
              {p.day !== null ? `Day ${p.day}` : 'No day'}
              {p.status === 'needs_review' && <div>Needs review</div>}
              {p.day_conflict && <div>Sources disagree on the day</div>}
              {p.provenance.length > 0 && (
                <div>From: {[...new Set(p.provenance.map((s) => s.source_id))].join(', ')}</div>
              )}
            </Popup>
          </CircleMarker>
        ))}
      </MapContainer>
      {days.length > 0 && (
        <ul className="map-legend" aria-label="Map day legend">
          {days.map((day) => (
            <li key={day ?? 'unscheduled'}>
              <span style={{ backgroundColor: dayColor(day) }} aria-hidden="true" />
              {day === null ? 'Unscheduled' : `Day ${day}`}
            </li>
          ))}
        </ul>
      )}
      {located.length < places.length && (
        <p className="notice warning">{places.length - located.length} place(s) have no location and are not shown.</p>
      )}
    </div>
  )
}
