import { useEffect, useState, type FormEvent } from 'react'
import {
  addBookingFile,
  addBookingText,
  deleteBooking,
  listBookings,
  updateBooking,
  type Booking,
} from '../api/bookings'
import type { Trip } from '../api/trips'

const LOW_CONFIDENCE = 0.6

function BookingRow({
  booking,
  onSave,
  onDelete,
}: {
  booking: Booking
  onSave: (id: number, patch: Partial<Booking>) => Promise<void>
  onDelete: (id: number) => void
}) {
  const [editing, setEditing] = useState(false)
  // Draft values live in state so typing does not touch the saved booking until Save.
  const [provider, setProvider] = useState(booking.provider ?? '')
  const [startDate, setStartDate] = useState(booking.start_date ?? '')
  const [endDate, setEndDate] = useState(booking.end_date ?? '')
  const [cost, setCost] = useState(booking.cost?.toString() ?? '')
  const [currency, setCurrency] = useState(booking.currency ?? '')

  async function save(event: FormEvent) {
    event.preventDefault()
    await onSave(booking.id, {
      provider: provider || null,
      start_date: startDate || null,
      end_date: endDate || null,
      cost: cost === '' ? null : Number(cost),
      currency: currency || null,
    })
    setEditing(false)
  }

  if (editing) {
    return (
      <li>
        <form onSubmit={save}>
          <label>
            Provider
            <input value={provider} onChange={(e) => setProvider(e.target.value)} />
          </label>
          <label>
            Start
            <input type="date" value={startDate} onChange={(e) => setStartDate(e.target.value)} />
          </label>
          <label>
            End
            <input type="date" value={endDate} onChange={(e) => setEndDate(e.target.value)} />
          </label>
          <label>
            Cost
            <input type="number" step="0.01" value={cost} onChange={(e) => setCost(e.target.value)} />
          </label>
          <label>
            Currency
            <input maxLength={3} value={currency} onChange={(e) => setCurrency(e.target.value)} />
          </label>
          <button type="submit">Save</button>
          <button type="button" onClick={() => setEditing(false)}>
            Cancel
          </button>
        </form>
      </li>
    )
  }

  return (
    <li>
      <strong>
        {booking.type}: {booking.provider ?? 'Unknown provider'}
      </strong>{' '}
      {booking.start_date ?? 'date unknown'}
      {booking.end_date && booking.end_date !== booking.start_date ? ` to ${booking.end_date}` : ''}
      {booking.origin || booking.destination
        ? ` (${[booking.origin, booking.destination].filter(Boolean).join(' → ')})`
        : ''}
      {booking.confirmation_code && ` · ref ${booking.confirmation_code}`}
      {booking.cost !== null && ` · ${booking.cost} ${booking.currency ?? ''}`}
      {booking.confidence < LOW_CONFIDENCE && <em> · low confidence, please check</em>}{' '}
      <button type="button" onClick={() => setEditing(true)}>
        Edit
      </button>
      <button type="button" onClick={() => onDelete(booking.id)}>
        Remove
      </button>
    </li>
  )
}

export default function Bookings({ trip }: { trip: Trip }) {
  const [bookings, setBookings] = useState<Booking[]>([])
  const [text, setText] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    listBookings(trip.id)
      .then(setBookings)
      .catch(() => setError('Could not load bookings'))
  }, [trip.id])

  // The server returns the timeline sorted, so reload instead of re-sorting on the client.
  const reload = () => listBookings(trip.id).then(setBookings)

  async function run(action: () => Promise<unknown>) {
    setBusy(true)
    setError(null)
    try {
      await action()
      await reload()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Something went wrong')
    } finally {
      setBusy(false)
    }
  }

  async function handlePaste(event: FormEvent) {
    event.preventDefault()
    await run(async () => {
      await addBookingText(trip.id, text)
      setText('')
    })
  }

  return (
    <section>
      <h2>Bookings</h2>
      <form onSubmit={handlePaste}>
        <label>
          Paste a confirmation
          <textarea rows={4} value={text} onChange={(e) => setText(e.target.value)} />
        </label>
        <button type="submit" disabled={busy || !text.trim()}>
          Add booking
        </button>
      </form>
      <label>
        Or upload a text file or PDF
        <input
          type="file"
          accept=".txt,.pdf,text/plain,application/pdf"
          disabled={busy}
          onChange={(e) => {
            const file = e.target.files?.[0]
            if (file) void run(() => addBookingFile(trip.id, file))
            e.target.value = ''
          }}
        />
      </label>

      {error && <p role="alert">{error}</p>}
      {bookings.length === 0 ? (
        <p>No bookings yet.</p>
      ) : (
        <ul>
          {bookings.map((b) => (
            <BookingRow
              key={b.id}
              booking={b}
              onSave={(id, patch) => run(() => updateBooking(trip.id, id, patch))}
              onDelete={(id) => void run(() => deleteBooking(trip.id, id))}
            />
          ))}
        </ul>
      )}
    </section>
  )
}
