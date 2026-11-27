import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import Trips from './Trips'

const existing = {
  id: 1,
  name: 'Japan 2027',
  region: 'Japan',
  start_date: null,
  end_date: null,
  home_currency: 'MYR',
  created_at: '2026-11-27T00:00:00Z',
}

function mockFetch(handler: (url: string, init?: RequestInit) => Response) {
  vi.stubGlobal('fetch', vi.fn(async (url: string, init?: RequestInit) => handler(url, init)))
}

const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })

afterEach(() => vi.unstubAllGlobals())

describe('Trips', () => {
  it('lists trips from the API', async () => {
    mockFetch(() => json([existing]))
    render(<Trips />)
    expect(await screen.findByText(/^Japan 2027/)).toBeInTheDocument()
  })

  it('adds a trip through the form', async () => {
    mockFetch((_url, init) =>
      init?.method === 'POST' ? json({ ...existing, id: 2, name: 'Paris' }, 201) : json([]),
    )
    render(<Trips />)
    await screen.findByText('No trips yet.')

    await userEvent.type(screen.getByLabelText('Name'), 'Paris')
    await userEvent.click(screen.getByRole('button', { name: 'Add trip' }))

    expect(await screen.findByText(/^Paris/)).toBeInTheDocument()
  })

  it('removes a trip after delete', async () => {
    mockFetch((_url, init) =>
      init?.method === 'DELETE' ? new Response(null, { status: 204 }) : json([existing]),
    )
    render(<Trips />)
    await userEvent.click(await screen.findByRole('button', { name: 'Delete Japan 2027' }))

    await waitFor(() => expect(screen.queryByText(/^Japan 2027/)).not.toBeInTheDocument())
  })
})
