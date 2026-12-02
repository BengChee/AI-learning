import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, expect, it, vi } from 'vitest'
import Runs from './Runs'

const run = {
  id: 2, model: 'test-model', created_at: '2026-11-30T12:00:00Z',
  sources_count: 2, places_count: 5, llm_calls: 2, tokens: 1500,
  latency_ms: 2500, cost_usd: 0.00004, failed_sources: [],
}
const json = (body: unknown) => new Response(JSON.stringify(body))
afterEach(() => { cleanup(); vi.unstubAllGlobals() })

it('shows actual usage, unknown costs and older runs', async () => {
  const fetcher = vi.fn()
    .mockResolvedValueOnce(json({ items: [run], next_offset: 1 }))
    .mockResolvedValueOnce(json({
      items: [{ ...run, id: 1, cost_usd: null, failed_sources: ['Source 2'] }], next_offset: null,
    }))
  vi.stubGlobal('fetch', fetcher)
  render(<Runs tripId={1} />)
  expect(await screen.findByText('test-model')).toBeInTheDocument()
  expect(screen.getByText('1500 tokens')).toBeInTheDocument()
  expect(screen.getByText('$0.000040 USD')).toBeInTheDocument()
  await userEvent.click(screen.getByRole('button', { name: 'Older runs' }))
  expect(await screen.findByText('Not recorded')).toBeInTheDocument()
  expect(screen.getByText(/Could not read: Source 2/)).toBeInTheDocument()
  expect(fetcher.mock.calls[1][0]).toContain('offset=1')
})

it('shows how many places were new and matched, or that the split was not recorded', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValueOnce(json({
    items: [
      { ...run, new_places_count: 3, matched_places_count: 2 },
      { ...run, id: 1, new_places_count: null, matched_places_count: null },
    ],
    next_offset: null,
  })))
  render(<Runs tripId={1} />)

  expect(await screen.findByText('3 new, 2 already in trip')).toBeInTheDocument()
  expect(screen.getByText('New vs already in trip not recorded')).toBeInTheDocument()
})

it('shows an honest empty state and retries a failed request', async () => {
  vi.stubGlobal('fetch', vi.fn()
    .mockResolvedValueOnce(new Response(null, { status: 500 }))
    .mockResolvedValueOnce(json({ items: [], next_offset: null })))
  render(<Runs tripId={1} />)
  expect(await screen.findByRole('alert')).toHaveTextContent('Could not load run history')
  await userEvent.click(screen.getByRole('button', { name: 'Retry run history' }))
  expect(await screen.findByText(/No imports yet/)).toBeInTheDocument()
})

const extractStep = {
  stage: 'extract', subject: 'blog', status: 'ok', error: null,
  prompt: [{ role: 'system', content: 'Extract places' }, { role: 'user', content: 'Day 1: Eiffel Tower' }],
  attempts: [
    { reply: 'Sorry, no JSON here', error: 'no JSON object found in model reply' },
    { reply: '{"places": []}', error: null },
  ],
  output: { places: [{ name: 'Eiffel Tower' }] },
  usage: { prompt_tokens: 20, completion_tokens: 10 },
}

it('opens a run trace with prompts, every attempt and the parsed output', async () => {
  const fetcher = vi.fn()
    .mockResolvedValueOnce(json({ items: [run], next_offset: null }))
    .mockResolvedValueOnce(json({ run_id: 2, trace_status: 'captured', steps: [extractStep] }))
  vi.stubGlobal('fetch', fetcher)
  render(<Runs tripId={1} />)

  await userEvent.click(await screen.findByRole('button', { name: 'Show trace for run 2' }))

  expect(fetcher.mock.calls[1][0]).toContain('/trips/1/runs/2/trace')
  expect(await screen.findByRole('heading', { name: 'Extract: blog' })).toBeInTheDocument()
  expect(screen.getByText('Day 1: Eiffel Tower')).toBeInTheDocument()
  expect(screen.getByText('Sorry, no JSON here')).toBeInTheDocument()
  expect(screen.getByText(/no JSON object found in model reply/)).toBeInTheDocument()
  expect(screen.getByText(/"name": "Eiffel Tower"/)).toBeInTheDocument()
})

const geocodeStep = {
  stage: 'geocode', subject: 'blog: Central Station', status: 'ok', error: null,
  prompt: [], attempts: [], usage: null,
  output: { query: 'Central Station, Paris', outcome: 'needs_review', reason: '2 plausible locations', chosen: null, candidates: [] },
}
const mergeStep = {
  stage: 'merge', subject: 'Eiffel Tower vs Tour Eiffel', status: 'ok', error: null,
  prompt: [{ role: 'system', content: 'Same place?' }, { role: 'user', content: 'A: Eiffel Tower' }],
  attempts: [{ reply: '{"same": true}', error: null }],
  output: { same: true, reason: 'same landmark' }, usage: { prompt_tokens: 10, completion_tokens: 5 },
}

it('shows geocode lookups and merge verdicts in pipeline order', async () => {
  vi.stubGlobal('fetch', vi.fn()
    .mockResolvedValueOnce(json({ items: [run], next_offset: null }))
    .mockResolvedValueOnce(json({ run_id: 2, trace_status: 'captured', steps: [extractStep, geocodeStep, mergeStep] })))
  render(<Runs tripId={1} />)

  await userEvent.click(await screen.findByRole('button', { name: 'Show trace for run 2' }))

  const headings = await screen.findAllByRole('heading', { level: 4 })
  expect(headings.map((h) => h.textContent)).toEqual([
    'Extract: blog', 'Geocode: blog: Central Station', 'Merge: Eiffel Tower vs Tour Eiffel',
  ])
  expect(screen.getByText('Query "Central Station, Paris": needs review (2 plausible locations)')).toBeInTheDocument()
  expect(screen.getByText('Verdict: same place (same landmark)')).toBeInTheDocument()
  expect(screen.queryByText('Prompt (0 messages)')).not.toBeInTheDocument()
})

it('deletes a trace only after confirmation and keeps the run', async () => {
  const fetcher = vi.fn()
    .mockResolvedValueOnce(json({ items: [run], next_offset: null }))
    .mockResolvedValueOnce(json({ run_id: 2, trace_status: 'captured', steps: [extractStep] }))
    .mockResolvedValueOnce(new Response(null, { status: 204 }))
  vi.stubGlobal('fetch', fetcher)
  render(<Runs tripId={1} />)
  await userEvent.click(await screen.findByRole('button', { name: 'Show trace for run 2' }))

  await userEvent.click(await screen.findByRole('button', { name: 'Delete trace' }))
  await userEvent.click(screen.getByRole('button', { name: 'Cancel' }))
  expect(fetcher).toHaveBeenCalledTimes(2)

  await userEvent.click(screen.getByRole('button', { name: 'Delete trace' }))
  expect(screen.getByText(/cannot be undone/)).toBeInTheDocument()
  await userEvent.click(screen.getByRole('button', { name: 'Yes, delete trace' }))

  expect(await screen.findByText(/trace was deleted/)).toBeInTheDocument()
  expect(fetcher.mock.calls[2][0]).toContain('/trips/1/runs/2/trace')
  expect(fetcher.mock.calls[2][1]).toMatchObject({ method: 'DELETE' })
  expect(screen.getByText('test-model')).toBeInTheDocument()
  expect(screen.queryByRole('heading', { name: 'Extract: blog' })).not.toBeInTheDocument()
})

it('explains when a run has no stored trace', async () => {
  vi.stubGlobal('fetch', vi.fn()
    .mockResolvedValueOnce(json({ items: [run], next_offset: null }))
    .mockResolvedValueOnce(json({ run_id: 2, trace_status: 'disabled', steps: [] })))
  render(<Runs tripId={1} />)

  await userEvent.click(await screen.findByRole('button', { name: 'Show trace for run 2' }))

  expect(await screen.findByText(/Trace capture was turned off/)).toBeInTheDocument()
})
