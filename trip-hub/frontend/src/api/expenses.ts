const API_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

export const CATEGORIES = ['transport', 'lodging', 'food', 'activities', 'shopping', 'other'] as const
export type Category = (typeof CATEGORIES)[number]

export type NewExpense = {
  description: string
  category: Category
  amount: number
  currency: string
  date: string | null
}

export type SummaryItem = {
  description: string
  category: Category
  amount: number
  currency: string
  date: string | null
  source: 'expense' | 'booking'
  source_id: number
  home_amount: number | null
}

export type Summary = {
  home_currency: string
  items: SummaryItem[]
  total_home: number
  by_category: Record<string, number>
  by_day: Record<string, number>
  by_currency: Record<string, number>
  unconverted: SummaryItem[]
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...init,
  })
  if (!res.ok) throw new Error(`Request failed: ${res.status}`)
  return res.status === 204 ? (undefined as T) : ((await res.json()) as T)
}

export const getSummary = (tripId: number, signal?: AbortSignal) =>
  request<Summary>(`/trips/${tripId}/expenses/summary`, { signal })

export const addExpense = (tripId: number, expense: NewExpense) =>
  request<unknown>(`/trips/${tripId}/expenses`, { method: 'POST', body: JSON.stringify(expense) })

export const deleteExpense = (tripId: number, id: number) =>
  request<void>(`/trips/${tripId}/expenses/${id}`, { method: 'DELETE' })
