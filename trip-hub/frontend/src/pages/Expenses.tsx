import { useEffect, useState, type FormEvent } from 'react'
import {
  addExpense,
  CATEGORIES,
  deleteExpense,
  getSummary,
  type Category,
  type Summary,
} from '../api/expenses'
import type { Trip } from '../api/trips'

function Totals({ title, totals, suffix }: { title: string; totals: Record<string, number>; suffix: string }) {
  const entries = Object.entries(totals)
  if (entries.length === 0) return null
  return (
    <div className="mini-totals">
      <h3>{title}</h3>
      <ul>
        {entries.map(([key, value]) => (
          <li key={key}>
            {key}: {value.toFixed(2)} {suffix}
          </li>
        ))}
      </ul>
    </div>
  )
}

export default function Expenses({ trip }: { trip: Trip }) {
  const [summary, setSummary] = useState<Summary | null>(null)
  const [error, setError] = useState<string | null>(null)
  // The form fields are controlled inputs, as in Trips.
  const [description, setDescription] = useState('')
  const [category, setCategory] = useState<Category>('food')
  const [amount, setAmount] = useState('')
  const [currency, setCurrency] = useState(trip.home_currency)
  const [date, setDate] = useState('')

  const reload = () =>
    getSummary(trip.id)
      .then(setSummary)
      .catch(() => setError('Could not load expenses'))

  useEffect(() => {
    getSummary(trip.id)
      .then(setSummary)
      .catch(() => setError('Could not load expenses'))
  }, [trip.id])

  async function handleAdd(event: FormEvent) {
    event.preventDefault()
    setError(null)
    try {
      await addExpense(trip.id, {
        description,
        category,
        amount: Number(amount),
        currency: currency.toUpperCase(),
        date: date || null,
      })
      setDescription('')
      setAmount('')
      await reload()
    } catch {
      setError('Could not add the expense')
    }
  }

  async function handleDelete(id: number) {
    try {
      await deleteExpense(trip.id, id)
      await reload()
    } catch {
      setError('Could not remove the expense')
    }
  }

  const home = summary?.home_currency ?? trip.home_currency

  return (
    <section id="expenses" className="panel expenses-panel" aria-labelledby="expenses-title" tabIndex={-1}>
      <div className="section-heading">
        <div><h2 id="expenses-title">Expenses</h2><p className="muted">Booking costs and everyday spending, in one place.</p></div>
        <span className="tag">{home}</span>
      </div>
      <form className="expense-form" onSubmit={handleAdd}>
        <label>
          Description
          <input placeholder="e.g. Lunch at the market" value={description} onChange={(e) => setDescription(e.target.value)} required />
        </label>
        <label>
          Category
          <select value={category} onChange={(e) => setCategory(e.target.value as Category)}>
            {CATEGORIES.map((c) => (
              <option key={c}>{c}</option>
            ))}
          </select>
        </label>
        <label>
          Amount
          <input
            type="number"
            step="0.01"
            min="0.01"
            value={amount}
            onChange={(e) => setAmount(e.target.value)}
            required
          />
        </label>
        <label>
          Currency
          <input
            maxLength={3}
            minLength={3}
            value={currency}
            onChange={(e) => setCurrency(e.target.value)}
            required
          />
        </label>
        <label>
          Date
          <input type="date" value={date} onChange={(e) => setDate(e.target.value)} />
        </label>
        <button type="submit">Add expense</button>
      </form>

      {error && <p role="alert">{error}</p>}
      {summary && summary.items.length === 0 && <p className="empty-state">No expenses yet.</p>}
      {summary && summary.items.length > 0 && (
        <>
          <div className="table-scroll" role="region" aria-label="Expense details" tabIndex={0}>
          <table>
            <caption className="sr-only">Expense details and amounts converted to {home}</caption>
            <thead>
              <tr>
                <th scope="col">Date</th>
                <th scope="col">Description</th>
                <th scope="col">Category</th>
                <th scope="col">Amount</th>
                <th scope="col">In {home}</th>
                <th scope="col"><span className="sr-only">Actions</span></th>
              </tr>
            </thead>
            <tbody>
              {summary.items.map((item) => (
                <tr key={`${item.source}-${item.source_id}`}>
                  <td>{item.date ?? 'undated'}</td>
                  <td>
                    {item.description}
                    {item.source === 'booking' && ' (booking)'}
                  </td>
                  <td>{item.category}</td>
                  <td>
                    {item.amount.toFixed(2)} {item.currency}
                  </td>
                  <td>{item.home_amount === null ? 'no rate' : item.home_amount.toFixed(2)}</td>
                  <td>
                    {item.source === 'expense' && (
                      <button className="quiet danger" type="button" onClick={() => handleDelete(item.source_id)}>
                        Remove
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          </div>
          <p className="expense-total">
            <strong>
              Total: {summary.total_home.toFixed(2)} {home}
            </strong>
            {summary.unconverted.length > 0 &&
              ` (excludes ${summary.unconverted.length} item(s) with no exchange rate)`}
          </p>
          <div className="totals-grid">
          <Totals title="By category" totals={summary.by_category} suffix={home} />
          <Totals title="By day" totals={summary.by_day} suffix={home} />
          <Totals title="By currency (original)" totals={summary.by_currency} suffix="" />
          </div>
        </>
      )}
      <p className="muted">Converted totals use illustrative, static exchange rates. Refresh after changing bookings to update their costs here.</p>
    </section>
  )
}
