import type { Place } from '../api/imports'

type Props = {
  places: Place[]
  // The parent owns the data; this component only reports what the user did ("lifting state up").
  onResolve: (placeId: number, providerId: string) => void
  onDelete: (placeId: number) => void
}

// Group places by trip day; places without a day go last.
function groupByDay(places: Place[]): [string, Place[]][] {
  const groups = new Map<string, Place[]>()
  for (const place of places) {
    const key = place.day === null ? 'Unscheduled' : `Day ${place.day}`
    groups.set(key, [...(groups.get(key) ?? []), place])
  }
  return [...groups.entries()]
}

export default function PlaceList({ places, onResolve, onDelete }: Props) {
  if (places.length === 0) return <p>No places yet. Paste an itinerary above.</p>

  return (
    <div>
      {groupByDay(places).map(([heading, group]) => (
        <section key={heading}>
          <h3>{heading}</h3>
          <ul>
            {group.map((place) => (
              <li key={place.id}>
                <strong>{place.name}</strong>
                {place.day_conflict && <em> (sources disagree on the day)</em>}
                {place.provenance.length > 1 && <span> · {place.provenance.length} sources</span>}{' '}
                <button onClick={() => onDelete(place.id)}>Remove {place.name}</button>
                {place.status === 'not_found' && <p role="note">Could not find this place on the map.</p>}
                {place.status === 'needs_review' && (
                  <div role="group" aria-label={`Choose location for ${place.name}`}>
                    <p>Which one did you mean?</p>
                    {place.candidates.map((c) => (
                      <button key={c.provider_id} onClick={() => onResolve(place.id, c.provider_id)}>
                        {c.display_name}
                      </button>
                    ))}
                  </div>
                )}
              </li>
            ))}
          </ul>
        </section>
      ))}
    </div>
  )
}
