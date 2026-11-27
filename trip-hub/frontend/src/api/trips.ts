const API_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

export type Trip = {
  id: number
  name: string
  region: string | null
  start_date: string | null
  end_date: string | null
  home_currency: string
  created_at: string
}

export type NewTrip = {
  name: string
  region?: string
  home_currency: string
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...init,
  })
  if (!res.ok) throw new Error(`Request failed: ${res.status}`)
  return res.status === 204 ? (undefined as T) : ((await res.json()) as T)
}

export const listTrips = () => request<Trip[]>('/trips')

export const createTrip = (trip: NewTrip) =>
  request<Trip>('/trips', { method: 'POST', body: JSON.stringify(trip) })

export const deleteTrip = (id: number) => request<void>(`/trips/${id}`, { method: 'DELETE' })
