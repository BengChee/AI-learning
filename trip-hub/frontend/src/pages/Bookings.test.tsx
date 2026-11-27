import { cleanup, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { Booking } from '../api/bookings'
import type { Trip } from '../api/trips'
import Bookings from './Bookings'

const trip: Trip = {
  id: 1,
  name: 'Portugal',
  region: null,
  start_date: null,
  end_date: null,
  home_currency: 'USD',
  created_at: '2026-11-27T00:00:00Z',
}

const booking: Booking = {
  id: 7,
  type: 'hotel',
  provider: 'Hotel Lumiere',
  start_date: '2026-05-12',
  end_date: '2026-05-15',
  origin: null,
  destination: 'Lisbon',
  confirmation_code: '7731-224',
  cost: 540,
  currency: 'USD',
  confidence: 0.4,
}

const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

describe('Bookings', () => {
  it('lists bookings and warns on low confidence', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => json([booking])))
    render(<Bookings trip={trip} />)
    expect(await screen.findByText(/Hotel Lumiere/)).toBeInTheDocument()
    expect(screen.getByText(/low confidence/)).toBeInTheDocument()
  })

  it('lets the user correct a bad parse', async () => {
    let current = booking
    const fetchMock = vi.fn(async (_url: string, init?: RequestInit) => {
      if (init?.method === 'PATCH') {
        current = { ...current, ...JSON.parse(String(init.body)), confidence: 1 }
        return json(current)
      }
      return json([current])
    })
    vi.stubGlobal('fetch', fetchMock)
    render(<Bookings trip={trip} />)
    await screen.findByText(/Hotel Lumiere/)

    await userEvent.click(screen.getByRole('button', { name: 'Edit' }))
    const cost = screen.getByLabelText('Cost')
    await userEvent.clear(cost)
    await userEvent.type(cost, '560')
    await userEvent.click(screen.getByRole('button', { name: 'Save' }))

    expect(await screen.findByText(/560 USD/)).toBeInTheDocument()
    await waitFor(() => expect(screen.queryByText(/low confidence/)).not.toBeInTheDocument())
    const patch = fetchMock.mock.calls.find(([, init]) => init?.method === 'PATCH')
    expect(JSON.parse(String(patch?.[1]?.body)).cost).toBe(560)
  })

  it('shows the API error when a paste cannot be parsed', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async (_url: string, init?: RequestInit) =>
        init?.method === 'POST' ? json({ detail: 'Could not parse booking: bad' }, 502) : json([]),
      ),
    )
    render(<Bookings trip={trip} />)
    await screen.findByText('No bookings yet.')
    await userEvent.type(screen.getByLabelText('Paste a confirmation'), 'garbage')
    await userEvent.click(screen.getByRole('button', { name: 'Add booking' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Could not parse booking')
  })
})
