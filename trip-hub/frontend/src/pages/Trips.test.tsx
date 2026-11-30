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
  it('shows loading rather than a false empty state while fetching trips', () => {
    vi.stubGlobal('fetch', vi.fn(() => new Promise<Response>(() => {})))
    render(<Trips />)
    expect(screen.getByRole('status')).toHaveTextContent('Loading your trips')
    expect(screen.queryByText('No trips yet.')).not.toBeInTheDocument()
  })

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
    const onDeleted = vi.fn()
    mockFetch((_url, init) =>
      init?.method === 'DELETE' ? new Response(null, { status: 204 }) : json([existing]),
    )
    render(<Trips onDeleted={onDeleted} />)
    await userEvent.click(await screen.findByRole('button', { name: 'Delete Japan 2027' }))

    await waitFor(() => expect(screen.queryByText(/^Japan 2027/)).not.toBeInTheDocument())
    expect(onDeleted).toHaveBeenCalledWith(existing.id)
  })

  it('keeps the selected trip when deletion fails', async () => {
    const onDeleted = vi.fn()
    mockFetch((_url, init) => init?.method === 'DELETE' ? json({}, 500) : json([existing]))
    render(<Trips onDeleted={onDeleted} />)
    await userEvent.click(await screen.findByRole('button', { name: 'Delete Japan 2027' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Could not delete trip')
    expect(screen.getByText(/^Japan 2027/)).toBeInTheDocument()
    expect(onDeleted).not.toHaveBeenCalled()
  })
})
