import { act, cleanup, render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, it, vi } from 'vitest'
import type { Place } from '../api/imports'
import RoutePlanner from './RoutePlanner'

const places: Place[] = Array.from({ length: 9 }, (_, i) => ({
  id: i + 1, name: `Stop ${i + 1}`, lat: i, lng: 1, status: 'ok',
  day: 1, day_conflict: false, candidates: [], provenance: [],
}))
const result = {
  orders_evaluated: 24, feasible_orders: 24, approximate: false,
  routes: [
    { place_ids: [1, 2, 3, 4, 5], duration_s: 600, distance_m: 4000, approximate: false },
    { place_ids: [1, 2, 3, 5, 4], duration_s: 720, distance_m: 5000, approximate: false },
    { place_ids: [1, 2, 4, 3, 5], duration_s: 900, distance_m: 6000, approximate: false },
  ],
}
const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

async function selectPlaces(count = 5) {
  const user = userEvent.setup()
  for (let i = 1; i <= count; i++) {
    await user.click(screen.getByRole('checkbox', { name: `Stop ${i}` }))
  }
  await user.selectOptions(screen.getByLabelText('Starting place'), '1')
  return user
}

it('posts five selected places and a start, then displays three ranked stop lists', async () => {
  const request = vi.fn(async () => json(result))
  vi.stubGlobal('fetch', request)
  render(<RoutePlanner tripId={7} places={places} />)
  expect(screen.getByRole('button', { name: 'Find top 3 routes' })).toBeDisabled()
  const user = await selectPlaces()
  await user.click(screen.getByRole('button', { name: 'Find top 3 routes' }))
  const routes = await screen.findByRole('list', { name: 'Recommended driving routes' })
  expect(within(routes).getAllByRole('heading', { level: 3 })).toHaveLength(3)
  expect(within(routes).getByText('10 min')).toBeInTheDocument()
  expect(within(routes).getByText('4.0 km')).toBeInTheDocument()
  const first = within(routes).getByRole('list', { name: 'Route 1 stops' })
  expect(within(first).getAllByRole('listitem').map(item => item.textContent))
    .toEqual(['Stop 1', 'Stop 2', 'Stop 3', 'Stop 4', 'Stop 5'])
  expect(screen.getByRole('status')).toHaveTextContent('24 visit orders')
  expect(request).toHaveBeenCalledWith(
    expect.stringContaining('/trips/7/route-recommendations'),
    expect.objectContaining({
      method: 'POST', body: JSON.stringify({ place_ids: [1, 2, 3, 4, 5], start_place_id: 1 }),
    }),
  )

  await user.selectOptions(screen.getByLabelText('Starting place'), '2')
  expect(screen.queryByRole('list', { name: 'Recommended driving routes' })).not.toBeInTheDocument()
  await user.click(screen.getByRole('checkbox', { name: 'Stop 2' }))
  expect(screen.getByLabelText('Starting place')).toHaveValue('')
  expect(screen.getByRole('button', { name: 'Find top 3 routes' })).toBeDisabled()
})

it('caps selection at eight and excludes places without coordinates', async () => {
  render(<RoutePlanner tripId={7} places={[
    ...places, { ...places[0], id: 10, name: 'Unlocated', lat: null },
  ]} />)
  expect(screen.getByRole('checkbox', { name: /Unlocated/ })).toBeDisabled()
  const user = await selectPlaces(8)
  expect(screen.getByRole('checkbox', { name: 'Stop 9' })).toBeDisabled()
  await user.click(screen.getByRole('checkbox', { name: 'Stop 8' }))
  expect(screen.getByRole('checkbox', { name: 'Stop 9' })).toBeEnabled()
})

it('shows loading and errors, and allows retry with the same selection', async () => {
  let finish: (value: Response) => void = () => { throw new Error('Request not started') }
  const request = vi.fn().mockImplementationOnce(() => new Promise<Response>(resolve => { finish = resolve }))
    .mockResolvedValueOnce(json({ orders_evaluated: 1, feasible_orders: 0, approximate: false, routes: [] }))
  vi.stubGlobal('fetch', request)
  render(<RoutePlanner tripId={7} places={places} />)
  const user = await selectPlaces(2)
  await user.click(screen.getByRole('button', { name: 'Find top 3 routes' }))
  expect(screen.getByRole('status')).toHaveTextContent(/Calculating/)
  expect(screen.getByLabelText('Starting place')).toBeDisabled()
  await act(async () => finish(json({ detail: 'failure' }, 502)))
  expect(await screen.findByRole('alert')).toHaveTextContent(/Could not calculate driving routes/)
  await user.click(screen.getByRole('button', { name: 'Find top 3 routes' }))
  expect(await screen.findByText(/No driving route connects all selected places/)).toBeInTheDocument()
  expect(screen.queryByRole('alert')).not.toBeInTheDocument()
})

it('labels fallback rankings and returns only the available number of routes', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => json({
    orders_evaluated: 1, feasible_orders: 1, approximate: true,
    routes: [{ ...result.routes[0], place_ids: [1, 2], approximate: true }],
  })))
  render(<RoutePlanner tripId={7} places={places} />)
  const user = await selectPlaces(2)
  await user.click(screen.getByRole('button', { name: 'Find top 3 routes' }))
  expect(await screen.findByText(/Rankings include straight-line estimates/)).toBeInTheDocument()
  expect(screen.getByText('Includes approximate legs')).toBeInTheDocument()
  expect(screen.getAllByRole('heading', { level: 3 })).toHaveLength(1)
})

it('cancels abandoned calculations and resets selection when locations or trips change', async () => {
  let signal: AbortSignal | undefined
  let finish: (value: Response) => void = () => { throw new Error('Request not started') }
  vi.stubGlobal('fetch', vi.fn((_url: string, init?: RequestInit) => {
    signal = init?.signal ?? undefined
    return new Promise<Response>(resolve => { finish = resolve })
  }))
  const { rerender } = render(<RoutePlanner tripId={7} places={places} />)
  const user = await selectPlaces(2)
  await user.click(screen.getByRole('button', { name: 'Find top 3 routes' }))
  rerender(<RoutePlanner tripId={7} places={places.map(p => p.id === 1 ? { ...p, lat: 20 } : p)} />)
  expect(signal?.aborted).toBe(true)
  await act(async () => finish(json(result)))
  expect(screen.queryByRole('list', { name: 'Recommended driving routes' })).not.toBeInTheDocument()
  expect(screen.getByRole('checkbox', { name: 'Stop 1' })).not.toBeChecked()
  await selectPlaces(2)
  rerender(<RoutePlanner tripId={8} places={places} />)
  expect(screen.getByLabelText('Starting place')).toHaveValue('')
})

it('explains how to start when fewer than two places are mapped', () => {
  render(<RoutePlanner tripId={7} places={[]} />)
  expect(screen.getByText(/Add at least two mapped places/)).toBeInTheDocument()
  expect(screen.queryByRole('button', { name: 'Find top 3 routes' })).not.toBeInTheDocument()
})
