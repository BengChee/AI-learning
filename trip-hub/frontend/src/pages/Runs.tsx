import { useEffect, useState } from 'react'
import { listRuns, type RunHistory, type RunPage } from '../api/imports'
import RunTrace from '../components/RunTrace'

function placeSplit(run: RunHistory): string {
  if (run.new_places_count == null || run.matched_places_count == null) {
    return 'New vs already in trip not recorded'
  }
  return `${run.new_places_count} new, ${run.matched_places_count} already in trip`
}

type State = { status: 'loading' } | { status: 'error' } | { status: 'ready'; page: RunPage }

export default function Runs({ tripId }: { tripId: number }) {
  const [offset, setOffset] = useState(0)
  const [attempt, setAttempt] = useState(0)
  const [state, setState] = useState<State>({ status: 'loading' })
  const [openTraceRunId, setOpenTraceRunId] = useState<number | null>(null)
  useEffect(() => {
    const controller = new AbortController()
    listRuns(tripId, offset, controller.signal).then(page => {
      if (!controller.signal.aborted) setState({ status: 'ready', page })
    }).catch(() => {
      if (!controller.signal.aborted) setState({ status: 'error' })
    })
    return () => controller.abort()
  }, [tripId, offset, attempt])

  function navigate(next: number) {
    setState({ status: 'loading' })
    setOffset(next)
  }

  return (
    <section id="runs" className="panel" aria-labelledby="runs-title" tabIndex={-1}>
      <div className="section-heading">
        <div><h2 id="runs-title">Import run history</h2>
          <p className="muted">Model usage and estimated API cost, not a provider bill.</p></div>
      </div>
      {state.status === 'loading' && <p role="status">Loading run history...</p>}
      {state.status === 'error' && <div>
        <p role="alert">Could not load run history.</p>
        <button type="button" onClick={() => {
          setState({ status: 'loading' }); setAttempt(n => n + 1)
        }}>Retry run history</button>
      </div>}
      {state.status === 'ready' && <>
        {state.page.items.length === 0 && <p className="empty-state">No imports yet. Sample places are not a model run.</p>}
        <div className="booking-list">
          {state.page.items.map(run => <article className="booking-row" key={run.id}>
            <h3>{run.model || 'Model not recorded'}</h3>
            <p className="muted"><time dateTime={run.created_at}>{new Date(run.created_at).toLocaleString()}</time></p>
            <dl className="route-metrics">
              <div><dt>Result</dt><dd>{run.places_count} places / {run.sources_count} sources</dd></div>
              <div><dt>Matching</dt><dd>{placeSplit(run)}</dd></div>
              <div><dt>Usage</dt><dd>{run.tokens} tokens</dd></div>
              <div><dt>LLM latency</dt><dd>{(run.latency_ms / 1000).toFixed(1)}s</dd></div>
              <div><dt>Estimated API cost</dt><dd>{run.cost_usd === null ? 'Not recorded' : `$${run.cost_usd.toFixed(6)} USD`}</dd></div>
            </dl>
            {run.failed_sources.length > 0 && <p className="notice">Could not read: {run.failed_sources.join(', ')}</p>}
            <button type="button" className="secondary" aria-expanded={openTraceRunId === run.id}
              aria-label={`${openTraceRunId === run.id ? 'Hide' : 'Show'} trace for run ${run.id}`}
              onClick={() => setOpenTraceRunId(current => current === run.id ? null : run.id)}>
              {openTraceRunId === run.id ? 'Hide trace' : 'Show trace'}
            </button>
            {openTraceRunId === run.id && <RunTrace tripId={tripId} runId={run.id} />}
          </article>)}
        </div>
        <div className="form-actions">
          {offset > 0 && <button className="secondary" onClick={() => navigate(0)}>Newest runs</button>}
          {state.page.next_offset !== null && <button className="secondary" onClick={() => {
            if (state.page.next_offset !== null) navigate(state.page.next_offset)
          }}>Older runs</button>}
        </div>
      </>}
      <p className="muted">Tokens include cached replies. Latency is summed LLM time, not total import time.
        Costs use configured rates; missing prices or failed sources stay unknown. Hardware and electricity are excluded.</p>
    </section>
  )
}
