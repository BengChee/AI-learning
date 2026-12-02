import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { Trip } from '../api/trips'
import Import from './Import'

const trip: Trip = {
  id: 1,
  name: 'Paris',
  region: null,
  start_date: null,
  end_date: null,
  home_currency: 'EUR',
  created_at: '2026-11-27T00:00:00Z',
}

const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })

afterEach(() => vi.unstubAllGlobals())

describe('Import', () => {
  it('imports pasted text and shows the merged places', async () => {
    const place = {
      id: 5,
      name: 'Louvre',
      lat: 48.86,
      lng: 2.33,
      status: 'ok',
      day: 1,
      day_conflict: false,
      candidates: [],
      provenance: [{ source_id: 'Source 1', name: 'Louvre', day: 1 }],
    }
    const run = {
      id: 1,
      model: 'm',
      sources_count: 1,
      places_count: 1,
      llm_calls: 1,
      tokens: 42,
      latency_ms: 1500,
      failed_sources: [],
    }
    vi.stubGlobal(
      'fetch',
      vi.fn(async (_url: string, init?: RequestInit) =>
        init?.method === 'POST' ? json({ run, places: [{ ...place, outcome: 'new' }] }, 201) : json([]),
      ),
    )
    render(<Import trip={trip} />)
    await screen.findByText(/No places yet/)

    await userEvent.type(screen.getByLabelText('Source 1'), 'Day 1: Louvre')
    await userEvent.click(screen.getByRole('button', { name: 'Import places' }))

    expect(await screen.findByText('Louvre')).toBeInTheDocument()
    expect(screen.getByRole('status')).toHaveTextContent('Imported 1 places from 1 sources')
  })

  it('marks re-imported places as already in the trip without listing them twice', async () => {
    const saved = {
      id: 5, name: 'Louvre', lat: 48.86, lng: 2.33, status: 'ok', day: 1, day_conflict: false,
      candidates: [], provenance: [{ source_id: 'Source 1', name: 'Louvre', day: 1 }],
    }
    const rejoined = {
      ...saved, outcome: 'existing',
      provenance: [...saved.provenance, { source_id: 'Source 1', name: 'Louvre', day: null }],
    }
    const added = { ...saved, id: 6, name: "Musee d'Orsay", outcome: 'new', provenance: [] }
    const run = {
      id: 2, model: 'm', sources_count: 1, places_count: 2, llm_calls: 1, tokens: 42,
      latency_ms: 1500, failed_sources: [],
    }
    vi.stubGlobal('fetch', vi.fn(async (_url: string, init?: RequestInit) =>
      init?.method === 'POST' ? json({ run, places: [rejoined, added] }, 201) : json([saved])))
    render(<Import trip={trip} />)
    await screen.findByText('Louvre')

    await userEvent.type(screen.getByLabelText('Source 1'), 'Louvre and Orsay')
    await userEvent.click(screen.getByRole('button', { name: 'Import places' }))

    expect(await screen.findByText("Musee d'Orsay")).toBeInTheDocument()
    expect(screen.getAllByText('Louvre')).toHaveLength(1)
    expect(screen.getAllByText('Already in trip')).toHaveLength(1)
    expect(screen.getByText('2 sources')).toBeInTheDocument()
    expect(screen.getByRole('status')).toHaveTextContent('1 new, 1 already in trip')
  })

  it('shows a day conflict when a re-import puts a saved place on another day', async () => {
    const saved = {
      id: 5, name: 'Louvre', lat: 48.86, lng: 2.33, status: 'ok', day: 1, day_conflict: false,
      candidates: [], provenance: [{ source_id: 'Source 1', name: 'Louvre', day: 1 }],
    }
    const rejoined = {
      ...saved, outcome: 'existing', day_conflict: true,
      provenance: [...saved.provenance, { source_id: 'Source 1', name: 'Louvre', day: 3 }],
    }
    const run = {
      id: 2, model: 'm', sources_count: 1, places_count: 1, llm_calls: 1, tokens: 42,
      latency_ms: 1500, failed_sources: [],
    }
    vi.stubGlobal('fetch', vi.fn(async (_url: string, init?: RequestInit) =>
      init?.method === 'POST' ? json({ run, places: [rejoined] }, 201) : json([saved])))
    render(<Import trip={trip} />)
    await screen.findByText('Louvre')
    expect(screen.queryByText(/sources disagree on the day/)).not.toBeInTheDocument()

    await userEvent.type(screen.getByLabelText('Source 1'), 'Day 3: Louvre')
    await userEvent.click(screen.getByRole('button', { name: 'Import places' }))

    expect(await screen.findByText(/sources disagree on the day/)).toBeInTheDocument()
    expect(screen.getByText('Already in trip')).toBeInTheDocument()
  })

  it('keeps the import button disabled while the box is empty', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => json([])))
    render(<Import trip={trip} />)
    expect(screen.getByRole('button', { name: 'Import places' })).toBeDisabled()
  })
})
