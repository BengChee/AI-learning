const API_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

export type TransportOption = {
  mode: string
  distance_m: number
  duration_s: number
  cost_usd: number
  approximate: boolean
}

export type Leg = {
  from_place_id: number
  to_place_id: number
  options: TransportOption[]
  recommended: string | null
  rationale: string
}

export async function listLegs(tripId: number): Promise<Leg[]> {
  const res = await fetch(`${API_URL}/trips/${tripId}/legs`)
  if (!res.ok) throw new Error(`Request failed: ${res.status}`)
  return (await res.json()) as Leg[]
}

export type RouteRecommendation = {
  place_ids: number[]
  duration_s: number
  distance_m: number
  approximate: boolean
}

export type RouteRecommendations = {
  orders_evaluated: number
  feasible_orders: number
  approximate: boolean
  routes: RouteRecommendation[]
}

export async function recommendRoutes(
  tripId: number, placeIds: number[], startPlaceId: number, signal: AbortSignal,
): Promise<RouteRecommendations> {
  const res = await fetch(`${API_URL}/trips/${tripId}/route-recommendations`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ place_ids: placeIds, start_place_id: startPlaceId }),
    signal,
  })
  if (!res.ok) {
    const message = res.status === 504 ? 'Route calculation timed out. Please try again.'
      : res.status === 404 ? 'A selected trip or place no longer exists. Refresh the trip and try again.'
        : res.status === 422 ? 'Select 2–8 distinct mapped places and a starting place from that selection.'
          : 'Could not calculate driving routes. Please try again.'
    throw new Error(message)
  }
  return (await res.json()) as RouteRecommendations
}
