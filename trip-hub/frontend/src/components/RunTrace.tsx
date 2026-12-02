import { useEffect, useState } from 'react'
import { deleteRunTrace, getRunTrace, type RunTrace as Trace, type TraceStatus, type TraceStep } from '../api/imports'

type State = { status: 'loading' } | { status: 'error' } | { status: 'ready'; trace: Trace }

const MISSING_TRACE_MESSAGES: Record<Exclude<TraceStatus, 'captured'>, string> = {
  disabled: 'Trace capture was turned off when this run was imported.',
  deleted: 'This run\'s trace was deleted. Run metadata above is kept.',
  unavailable: 'This run was imported before traces were stored.',
}

const STAGE_LABELS: Record<string, string> = { extract: 'Extract', geocode: 'Geocode', merge: 'Merge' }

const formatJson = (value: unknown) => JSON.stringify(value, null, 2)

const GEOCODE_OUTCOMES: Record<string, string> = { ok: 'located', needs_review: 'needs review', not_found: 'not found' }

const withReason = (text: string, reason: unknown) => (reason ? `${text} (${String(reason)})` : text)

// One-line reading of a step's result; the full output stays available below it.
function stepSummary(step: TraceStep): string | null {
  const output = step.output
  if (!output) return null
  if (step.stage === 'geocode') {
    const outcome = GEOCODE_OUTCOMES[String(output.outcome)] ?? String(output.outcome)
    return withReason(`Query "${String(output.query)}": ${outcome}`, output.reason)
  }
  if (step.stage === 'merge') {
    return withReason(`Verdict: ${output.same ? 'same place' : 'different places'}`, output.reason)
  }
  return null
}

function DeleteTrace({ onDelete }: { onDelete: () => Promise<void> }) {
  const [confirming, setConfirming] = useState(false)
  const [failed, setFailed] = useState(false)
  if (!confirming) {
    return <button type="button" className="secondary" onClick={() => setConfirming(true)}>Delete trace</button>
  }
  return (
    <div className="notice" role="group" aria-label="Confirm trace deletion">
      <p>Delete this run's stored prompts and replies? Run metadata is kept. This cannot be undone.</p>
      {failed && <p role="alert">Could not delete the trace. Try again.</p>}
      <button type="button" onClick={() => onDelete().catch(() => setFailed(true))}>Yes, delete trace</button>{' '}
      <button type="button" className="secondary" onClick={() => setConfirming(false)}>Cancel</button>
    </div>
  )
}

function TraceStepView({ step }: { step: TraceStep }) {
  const summary = stepSummary(step)
  return (
    <article className="trace-step">
      <h4>{STAGE_LABELS[step.stage] ?? step.stage}: {step.subject}</h4>
      {step.status === 'failed' && <p className="notice">Failed: {step.error}</p>}
      {summary && <p>{summary}</p>}
      {step.prompt.length > 0 && <details>
        <summary>Prompt ({step.prompt.length} messages)</summary>
        {step.prompt.map((message, index) => <div key={index}>
          <p className="muted">{message.role}</p>
          <pre>{message.content}</pre>
        </div>)}
      </details>}
      {step.attempts.length > 0 && <ol className="trace-attempts">
        {step.attempts.map((attempt, index) => <li key={index}>
          <pre>{attempt.reply}</pre>
          {attempt.error && <p className="notice">Rejected: {attempt.error}</p>}
        </li>)}
      </ol>}
      {step.output && <details>
        <summary>Parsed output</summary>
        <pre>{formatJson(step.output)}</pre>
      </details>}
    </article>
  )
}

export default function RunTrace({ tripId, runId }: { tripId: number; runId: number }) {
  const [state, setState] = useState<State>({ status: 'loading' })
  useEffect(() => {
    const controller = new AbortController()
    getRunTrace(tripId, runId, controller.signal).then(trace => {
      if (!controller.signal.aborted) setState({ status: 'ready', trace })
    }).catch(() => {
      if (!controller.signal.aborted) setState({ status: 'error' })
    })
    return () => controller.abort()
  }, [tripId, runId])

  if (state.status === 'loading') return <p role="status">Loading trace...</p>
  if (state.status === 'error') return <p role="alert">Could not load this run's trace.</p>
  const { trace } = state
  if (trace.trace_status !== 'captured') {
    return <p className="empty-state">{MISSING_TRACE_MESSAGES[trace.trace_status]}</p>
  }
  async function handleDelete() {
    await deleteRunTrace(tripId, runId)
    setState({ status: 'ready', trace: { run_id: runId, trace_status: 'deleted', steps: [] } })
  }
  return (
    <div className="run-trace">
      <DeleteTrace onDelete={handleDelete} />
      {trace.steps.map((step, index) => <TraceStepView key={index} step={step} />)}
    </div>
  )
}
