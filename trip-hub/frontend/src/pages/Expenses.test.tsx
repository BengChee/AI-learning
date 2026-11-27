import { cleanup, render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { Summary } from '../api/expenses'
import type { Trip } from '../api/trips'
import Expenses from './Expenses'

const trip: Trip = {
  id: 1,
  name: 'Portugal',
  region: null,
  start_date: null,
  end_date: null,
  home_currency: 'MYR',
  created_at: '2026-11-27T00:00:00Z',
}

const summary: Summary = {
  home_currency: 'MYR',
  total_home: 966.63,
  by_category: { food: 50, transport: 916.63 },
  by_day: { '2026-05-12': 966.63 },
  by_currency: { EUR: 187.4, MYR: 50, ZZZ: 10 },
  unconverted: [
    {
      description: 'Mystery',
      category: 'other',
      amount: 10,
      currency: 'ZZZ',
      date: null,
      source: 'expense',
      source_id: 3,
      home_amount: null,
    },
  ],
  items: [
    {
      description: 'Flight Air France',
      category: 'transport',
      amount: 187.4,
      currency: 'EUR',
      date: '2026-05-12',
      source: 'booking',
      source_id: 1,
      home_amount: 916.63,
    },
    {
      description: 'Mystery',
      category: 'other',
      amount: 10,
      currency: 'ZZZ',
      date: null,
      source: 'expense',
      source_id: 3,
      home_amount: null,
    },
  ],
}

const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

describe('Expenses', () => {
  it('shows converted amounts, totals and flags items with no rate', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => json(summary)))
    render(<Expenses trip={trip} />)

    const flightRow = (await screen.findByText(/Flight Air France/)).closest('tr')!
    expect(within(flightRow).getByText('916.63')).toBeInTheDocument()
    expect(within(flightRow).queryByRole('button')).not.toBeInTheDocument() // bookings are read-only here
    expect(screen.getByText('no rate')).toBeInTheDocument()
    expect(screen.getByText(/Total: 966.63 MYR/)).toBeInTheDocument()
    expect(screen.getByText(/excludes 1 item/)).toBeInTheDocument()
    expect(screen.getByText('food: 50.00 MYR')).toBeInTheDocument()
  })

  it('posts a new expense and reloads the summary', async () => {
    const fetchMock = vi.fn(async (_url: string, init?: RequestInit) =>
      init?.method === 'POST' ? json({}, 201) : json({ ...summary, items: [], unconverted: [] }),
    )
    vi.stubGlobal('fetch', fetchMock)
    render(<Expenses trip={trip} />)
    await screen.findByText('No expenses yet.')

    await userEvent.type(screen.getByLabelText('Description'), 'Dinner')
    await userEvent.type(screen.getByLabelText('Amount'), '25.5')
    await userEvent.click(screen.getByRole('button', { name: 'Add expense' }))

    const post = fetchMock.mock.calls.find(([, init]) => init?.method === 'POST')
    expect(JSON.parse(String(post?.[1]?.body))).toMatchObject({
      description: 'Dinner',
      amount: 25.5,
      currency: 'MYR',
      category: 'food',
    })
  })
})
