import type { Place } from '../api/imports'
import type { Leg, TransportOption } from '../api/transport'

function formatOption(o: TransportOption): string {
  const km = (o.distance_m / 1000).toFixed(1)
  const minutes = Math.round(o.duration_s / 60)
  const cost = o.cost_usd === 0 ? 'free' : `$${o.cost_usd.toFixed(2)}`
  return `${o.mode}: ${km} km, ${minutes} min, ${cost}${o.approximate ? ' (approximate)' : ''}`
}

export default function Legs({
  places, legs, description = 'Compare the journey between stops. Costs are estimates in USD.',
}: { places: Place[]; legs: Leg[]; description?: string }) {
  // Look places up by id so each leg can show names instead of numbers.
  const nameById = new Map(places.map((p) => [p.id, p.name]))

  if (legs.length === 0) return null
  return (
    <section className="panel">
      <div className="section-heading">
        <div><h2>Getting around</h2><p className="muted">{description}</p></div>
      </div>
      <ol className="transport-list">
        {legs.map((leg) => (
          <li key={`${leg.from_place_id}-${leg.to_place_id}`}>
            <strong>
              {nameById.get(leg.from_place_id)} → {nameById.get(leg.to_place_id)}
            </strong>
            {leg.recommended && <p className="recommendation">Recommended: {leg.recommended}. {leg.rationale}</p>}
            {!leg.recommended && <p className="muted">{leg.rationale}</p>}
            <ul className="transport-options">
              {leg.options.map((o) => (
                <li key={o.mode} data-recommended={o.mode === leg.recommended}>{formatOption(o)}</li>
              ))}
            </ul>
          </li>
        ))}
      </ol>
    </section>
  )
}
