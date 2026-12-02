const API_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

export type Candidate = {
  provider_id: string
  display_name: string
  lat: number
  lng: number
}

export type Place = {
  id: number
  name: string
  lat: number | null
  lng: number | null
  status: 'ok' | 'needs_review' | 'not_found'
  day: number | null
  day_conflict: boolean
  candidates: Candidate[]
  provenance: { source_id: string; name: string; day: number | null }[]
}

export type ImportRun = {
  id: number
  model: string
  sources_count: number
  places_count: number
  // null for runs imported before the split was recorded
  new_places_count?: number | null
  matched_places_count?: number | null
  llm_calls: number
  tokens: number
  latency_ms: number
  failed_sources: string[]
}

export type SourceInput = { label: string; text: string }

export type ImportedPlace = Place & { outcome: 'new' | 'existing' }

export type RunHistory = ImportRun & { created_at: string; cost_usd: number | null }
export type RunPage = { items: RunHistory[]; next_offset: number | null }

export const listRuns = (tripId: number, offset = 0, signal?: AbortSignal) =>
  request<RunPage>(`/trips/${tripId}/runs?offset=${offset}`, { signal })

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...init,
  })
  if (!res.ok) throw new Error(`Request failed: ${res.status}`)
  return res.status === 204 ? (undefined as T) : ((await res.json()) as T)
}

export const listPlaces = (tripId: number) => request<Place[]>(`/trips/${tripId}/places`)

export const importSources = (tripId: number, sources: SourceInput[]) =>
  request<{ run: ImportRun; places: ImportedPlace[] }>(`/trips/${tripId}/import`, {
    method: 'POST',
    body: JSON.stringify({ sources }),
  })

export const resolvePlace = (tripId: number, placeId: number, providerId: string) =>
  request<Place>(`/trips/${tripId}/places/${placeId}/resolve`, {
    method: 'POST',
    body: JSON.stringify({ provider_id: providerId }),
  })

export const deletePlace = (tripId: number, placeId: number) =>
  request<void>(`/trips/${tripId}/places/${placeId}`, { method: 'DELETE' })

export type TraceStatus = 'captured' | 'disabled' | 'deleted' | 'unavailable'
export type TraceAttempt = { reply: string; error: string | null }
export type TraceStep = {
  stage: string
  subject: string
  status: 'ok' | 'failed'
  error: string | null
  prompt: { role: string; content: string }[]
  attempts: TraceAttempt[]
  output: Record<string, unknown> | null
  usage: Record<string, unknown> | null
}
export type RunTrace = { run_id: number; trace_status: TraceStatus; steps: TraceStep[] }

export const getRunTrace = (tripId: number, runId: number, signal?: AbortSignal) =>
  request<RunTrace>(`/trips/${tripId}/runs/${runId}/trace`, { signal })

export const deleteRunTrace = (tripId: number, runId: number) =>
  request<void>(`/trips/${tripId}/runs/${runId}/trace`, { method: 'DELETE' })
