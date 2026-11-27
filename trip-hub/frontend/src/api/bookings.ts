const API_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

export type BookingType = 'flight' | 'hotel' | 'other'

export type Booking = {
  id: number
  type: BookingType
  provider: string | null
  start_date: string | null
  end_date: string | null
  origin: string | null
  destination: string | null
  confirmation_code: string | null
  cost: number | null
  currency: string | null
  confidence: number
}

export type BookingPatch = Partial<Omit<Booking, 'id' | 'confidence'>>

async function request<T>(path: string, init?: RequestInit, json = true): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, {
    // For file uploads the browser must set the multipart Content-Type itself.
    headers: json ? { 'Content-Type': 'application/json' } : undefined,
    ...init,
  })
  if (!res.ok) {
    const detail = await res
      .json()
      .then((body: { detail?: unknown }) => (typeof body.detail === 'string' ? body.detail : ''))
      .catch(() => '')
    throw new Error(detail || `Request failed: ${res.status}`)
  }
  return res.status === 204 ? (undefined as T) : ((await res.json()) as T)
}

export const listBookings = (tripId: number) => request<Booking[]>(`/trips/${tripId}/bookings`)

export const addBookingText = (tripId: number, text: string) =>
  request<Booking>(`/trips/${tripId}/bookings`, {
    method: 'POST',
    body: JSON.stringify({ text }),
  })

export const addBookingFile = (tripId: number, file: File) => {
  const form = new FormData()
  form.append('file', file)
  return request<Booking>(`/trips/${tripId}/bookings/upload`, { method: 'POST', body: form }, false)
}

export const updateBooking = (tripId: number, id: number, patch: BookingPatch) =>
  request<Booking>(`/trips/${tripId}/bookings/${id}`, {
    method: 'PATCH',
    body: JSON.stringify(patch),
  })

export const deleteBooking = (tripId: number, id: number) =>
  request<void>(`/trips/${tripId}/bookings/${id}`, { method: 'DELETE' })
