import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, it, vi } from 'vitest'
import App from './App'

afterEach(() => vi.unstubAllGlobals())

it('only clears the workspace when its selected trip is deleted', async () => {
  const trips = [
    { id: 1, name: 'Kyoto', region: 'Japan', home_currency: 'USD' },
    { id: 2, name: 'Lisbon', region: 'Portugal', home_currency: 'EUR' },
  ]
  vi.stubGlobal('fetch', vi.fn(async (url: string, init?: RequestInit) => {
    if (init?.method === 'DELETE') return new Response(null, { status: 204 })
    if (new URL(url).pathname.endsWith('/runs')) return new Response(JSON.stringify({ items: [], next_offset: null }))
    const body = url.endsWith('/trips') ? trips
      : url.endsWith('/summary') ? { items: [], home_currency: 'USD' }
        : url.endsWith('/health') ? { status: 'ok' } : []
    return new Response(JSON.stringify(body), { headers: { 'Content-Type': 'application/json' } })
  }))
  render(<App />)
  await userEvent.click(await screen.findByRole('button', { name: 'Open Kyoto' }))
  expect(screen.getByRole('heading', { level: 1, name: 'Kyoto' })).toBeInTheDocument()

  await userEvent.click(screen.getByRole('button', { name: 'Delete Lisbon' }))
  await waitFor(() => expect(screen.queryByRole('button', { name: 'Open Lisbon' })).not.toBeInTheDocument())
  expect(screen.getByRole('heading', { level: 1, name: 'Kyoto' })).toBeInTheDocument()

  await userEvent.click(screen.getByRole('button', { name: 'Delete Kyoto' }))
  expect(await screen.findByRole('heading', { level: 1, name: 'Your plans, all together.' })).toBeInTheDocument()
  expect(screen.queryByRole('heading', { name: 'Bookings' })).not.toBeInTheDocument()
})
