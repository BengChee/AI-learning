import { act, cleanup, render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, it, vi } from 'vitest'
import type { Place } from '../api/imports'
import type { Leg } from '../api/transport'
import type { Trip as TripType } from '../api/trips'
import Trip from './Trip'

const trip: TripType = {
  id: 1, name: 'Selected routes', region: null, start_date: null, end_date: null,
  home_currency: 'USD', created_at: '2026-11-30',
}
const places: Place[] = ['A', 'B', 'C', 'D'].map((name, i) => ({
  id: i + 1, name, lat: i, lng: 1, status: 'ok', day: i + 1,
  day_conflict: false, candidates: [], provenance: [],
}))
const recommendations = {
  orders_evaluated: 2, feasible_orders: 2, approximate: false,
  routes: [[1, 3, 2], [1, 2, 3]].map(place_ids => ({
    place_ids, duration_s: 600, distance_m: 2000, approximate: false,
  })),
}
const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })
function legs(order: number[]): Leg[] {
  return order.slice(1).map((id, i) => ({
    from_place_id: order[i], to_place_id: id, recommended: id === 3 ? 'cycle' : 'walk',
    rationale: 'Fixture recommendation',
    options: [{
      mode: id === 3 ? 'cycle' : 'walk', duration_s: 600, distance_m: 1000,
      cost_usd: 0, approximate: false,
    }],
  }))
}

function mockApi(onLegs: (ids: number[], signal?: AbortSignal | null) => Promise<Response> = async ids => json(legs(ids))) {
  let savedPlaces = [...places]
  const request = vi.fn(async (url: string, init?: RequestInit) => {
    const parsed = new URL(url)
    if (init?.method === 'DELETE') {
      savedPlaces = savedPlaces.filter(p => p.id !== Number(parsed.pathname.split('/').pop()))
      return new Response(null, { status: 204 })
    }
    if (parsed.pathname.endsWith('/route-recommendations')) return json(recommendations)
    if (parsed.pathname.endsWith('/places')) return json(savedPlaces)
    if (parsed.pathname.endsWith('/runs')) return json({ items: [], next_offset: null })
    if (parsed.pathname.endsWith('/legs')) {
      const selected = parsed.searchParams.getAll('place_ids').map(Number)
      return onLegs(selected.length ? selected : savedPlaces.map(p => p.id), init?.signal)
    }
    if (parsed.pathname.endsWith('/summary')) return json({
      home_currency: 'USD', total_home: 0, by_category: {}, by_day: {}, by_currency: {},
      unconverted: [], items: [],
    })
    return json([])
  })
  vi.stubGlobal('fetch', request)
  return request
}

async function findRoutes() {
  const user = userEvent.setup()
  await screen.findByRole('checkbox', { name: 'A' })
  for (const name of ['A', 'B', 'C']) await user.click(screen.getByRole('checkbox', { name }))
  await user.selectOptions(screen.getByLabelText('Starting place'), '1')
  await user.click(screen.getByRole('button', { name: 'Find top 3 routes' }))
  await screen.findByRole('heading', { name: 'Route 2' })
  return user
}

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

it('refreshes expenses after booking add, edit and removal without losing an expense draft', async () => {
  let cost: number | null = null
  vi.stubGlobal('fetch', vi.fn(async (url: string, init?: RequestInit) => {
    const path = new URL(url).pathname
    const booking = () => ({
      id: 1, type: 'hotel', provider: 'Demo Hotel', start_date: null, end_date: null,
      origin: null, destination: null, confirmation_code: null, cost, currency: 'USD', confidence: 1,
    })
    if (path.includes('/bookings')) {
      if (init?.method === 'POST') cost = 100
      if (init?.method === 'PATCH') cost = JSON.parse(String(init.body)).cost
      if (init?.method === 'DELETE') { cost = null; return new Response(null, { status: 204 }) }
      return json(init?.method ? booking() : cost === null ? [] : [booking()])
    }
    if (path.endsWith('/summary')) return json({
      home_currency: 'USD', total_home: cost ?? 0, by_category: {}, by_day: {}, by_currency: {},
      unconverted: [], items: cost === null ? [] : [{
        source: 'booking', source_id: 1, description: 'Demo Hotel', category: 'lodging',
        amount: cost, currency: 'USD', home_amount: cost, date: null,
      }],
    })
    if (path.endsWith('/runs')) return json({ items: [], next_offset: null })
    return json([])
  }))
  render(<Trip trip={trip} />)
  const user = userEvent.setup()
  await user.type(screen.getByLabelText('Description'), 'Keep this draft')
  const bookings = screen.getByRole('region', { name: 'Bookings' })
  const expenses = screen.getByRole('region', { name: 'Expenses' })
  await user.type(screen.getByLabelText('Paste a confirmation'), 'Demo Hotel, USD 100')
  await user.click(within(bookings).getByRole('button', { name: 'Add booking' }))
  expect(await within(expenses).findByText('Total: 100.00 USD')).toBeInTheDocument()
  await user.click(within(bookings).getByRole('button', { name: 'Edit' }))
  await user.clear(screen.getByLabelText('Cost'))
  await user.type(screen.getByLabelText('Cost'), '120')
  await user.click(within(bookings).getByRole('button', { name: 'Save' }))
  expect(await within(expenses).findByText('Total: 120.00 USD')).toBeInTheDocument()
  await user.click(within(bookings).getByRole('button', { name: 'Remove' }))
  expect(await within(expenses).findByText('No expenses yet.')).toBeInTheDocument()
  expect(screen.getByLabelText('Description')).toHaveValue('Keep this draft')
})

it('refreshes Getting around in the selected order and restores itinerary order', async () => {
  const request = mockApi()
  render(<Trip trip={trip} />)
  const user = await findRoutes()
  const transport = screen.getByRole('region', { name: 'Getting around' })
  await user.click(screen.getByRole('button', { name: 'Show transport for Route 1' }))
  expect(await within(transport).findByText('A → C')).toBeInTheDocument()
  expect(within(transport).getByText('C → B')).toBeInTheDocument()
  expect(within(transport).getByText(/Recommended: cycle/)).toBeInTheDocument()
  expect(within(transport).queryByText('C → D')).not.toBeInTheDocument()
  expect(screen.getByRole('button', { name: 'Show transport for Route 1' })).toHaveAttribute('aria-pressed', 'true')

  await user.click(screen.getByRole('button', { name: 'Show transport for Route 2' }))
  expect(await within(transport).findByText('A → B')).toBeInTheDocument()
  expect(within(transport).getByText('B → C')).toBeInTheDocument()
  expect(within(transport).queryByText('C → B')).not.toBeInTheDocument()
  expect(screen.getByRole('button', { name: 'Show transport for Route 1' })).toHaveAttribute('aria-pressed', 'false')
  expect(screen.getByRole('button', { name: 'Show transport for Route 2' })).toHaveAttribute('aria-pressed', 'true')

  await user.click(screen.getByRole('button', { name: 'Use itinerary order' }))
  expect(await within(transport).findByText('C → D')).toBeInTheDocument()
  expect(request.mock.calls.filter(([, init]) => init?.method && init.method !== 'POST')).toHaveLength(0)
  expect(request.mock.calls.filter(([, init]) => init?.method === 'POST').map(([url]) => url))
    .toEqual([expect.stringContaining('/route-recommendations')])
})

it('ignores late responses after switching routes, including the original itinerary request', async () => {
  const pending: { ids: number[]; signal?: AbortSignal | null; resolve: (value: Response) => void }[] = []
  mockApi((ids, signal) => new Promise(resolve => pending.push({ ids, signal, resolve })))
  render(<Trip trip={trip} />)
  const user = await findRoutes()
  const transport = screen.getByRole('region', { name: 'Getting around' })
  await user.click(screen.getByRole('button', { name: 'Show transport for Route 1' }))
  expect(within(transport).getByRole('status')).toHaveTextContent('Loading transport options')
  await user.click(screen.getByRole('button', { name: 'Show transport for Route 2' }))
  expect(pending.map(p => p.ids)).toEqual([[1, 2, 3, 4], [1, 3, 2], [1, 2, 3]])
  expect(pending[0].signal?.aborted).toBe(true)
  expect(pending[1].signal?.aborted).toBe(true)
  await act(async () => pending[2].resolve(json(legs(pending[2].ids))))
  expect(within(transport).getByText('B → C')).toBeInTheDocument()
  await act(async () => {
    pending[1].resolve(json(legs(pending[1].ids)))
    pending[0].resolve(json(legs(pending[0].ids)))
  })
  expect(within(transport).queryByText('C → B')).not.toBeInTheDocument()
  expect(within(transport).queryByText('C → D')).not.toBeInTheDocument()
  expect(within(transport).getByText('B → C')).toBeInTheDocument()
})

it('clears stale transport on failure, retries, and resets when planner inputs change', async () => {
  let fail = true
  mockApi(async ids => ids.length === 3 && fail ? json({}, 502) : json(legs(ids)))
  render(<Trip trip={trip} />)
  const user = await findRoutes()
  const transport = screen.getByRole('region', { name: 'Getting around' })
  await user.click(screen.getByRole('button', { name: 'Show transport for Route 1' }))
  expect(await within(transport).findByRole('alert')).toHaveTextContent('Could not load transport options')
  expect(within(transport).queryByText('A → B')).not.toBeInTheDocument()
  fail = false
  await user.click(within(transport).getByRole('button', { name: 'Retry transport' }))
  expect(await within(transport).findByText('C → B')).toBeInTheDocument()
  await user.selectOptions(screen.getByLabelText('Starting place'), '2')
  expect(await within(transport).findByText('C → D')).toBeInTheDocument()
  expect(screen.queryByRole('button', { name: 'Use itinerary order' })).not.toBeInTheDocument()
})

it('drops the selected route when a place is removed from the itinerary', async () => {
  mockApi()
  render(<Trip trip={trip} />)
  const user = await findRoutes()
  await user.click(screen.getByRole('button', { name: 'Show transport for Route 1' }))
  await screen.findByText('C → B')
  await user.click(screen.getByRole('button', { name: 'Remove C' }))
  const transport = screen.getByRole('region', { name: 'Getting around' })
  expect(await within(transport).findByText('B → D')).toBeInTheDocument()
  expect(within(transport).queryByText('C → B')).not.toBeInTheDocument()
  expect(screen.queryByRole('button', { name: 'Use itinerary order' })).not.toBeInTheDocument()
})
