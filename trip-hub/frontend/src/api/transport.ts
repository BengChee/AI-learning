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
