import type { Place } from '../api/imports'

type Props = {
  places: Place[]
  // Places the latest import matched to an already saved place.
  alreadyInTripIds?: ReadonlySet<number>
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

export default function PlaceList({ places, alreadyInTripIds = new Set(), onResolve, onDelete }: Props) {
  if (places.length === 0) return <p className="empty-state">No places yet. Paste an itinerary above.</p>

  return (
    <div className="day-groups">
      {groupByDay(places).map(([heading, group]) => (
        <section className="day-group" key={heading}>
          <h3>{heading}</h3>
          <ul className="place-list">
            {group.map((place) => (
              <li className="place-item" key={place.id}>
                <div className="place-heading">
                <strong>{place.name}</strong>
                <button className="quiet danger" aria-label={`Remove ${place.name}`} onClick={() => onDelete(place.id)}>Remove</button>
                </div>
                {alreadyInTripIds.has(place.id) && <span className="badge">Already in trip</span>}
                {place.provenance.length > 1 && <span className="muted">{place.provenance.length} sources</span>}
                {place.day_conflict && <p className="notice warning">Review needed: sources disagree on the day.</p>}
                {place.status === 'not_found' && <p className="notice warning" role="note">Could not find this place on the map.</p>}
                {place.status === 'needs_review' && (
                  <div className="candidate-choices" role="group" aria-label={`Choose location for ${place.name}`}>
                    <p className="notice warning">Which one did you mean?</p>
                    {place.candidates.map((c) => (
                      <button className="secondary" key={c.provider_id} onClick={() => onResolve(place.id, c.provider_id)}>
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
