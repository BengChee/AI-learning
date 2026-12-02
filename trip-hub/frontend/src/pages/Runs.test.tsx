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

it('explains when a run has no stored trace', async () => {
  vi.stubGlobal('fetch', vi.fn()
    .mockResolvedValueOnce(json({ items: [run], next_offset: null }))
    .mockResolvedValueOnce(json({ run_id: 2, trace_status: 'disabled', steps: [] })))
  render(<Runs tripId={1} />)

  await userEvent.click(await screen.findByRole('button', { name: 'Show trace for run 2' }))

  expect(await screen.findByText(/Trace capture was turned off/)).toBeInTheDocument()
})
