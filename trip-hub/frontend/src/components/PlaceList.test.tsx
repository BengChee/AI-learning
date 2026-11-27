import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import type { Place } from '../api/imports'
import PlaceList from './PlaceList'

const base: Place = {
  id: 1,
  name: 'Central Station',
  lat: null,
  lng: null,
  status: 'needs_review',
  day: 1,
  day_conflict: false,
  candidates: [
    { provider_id: 'syd', display_name: 'Central Station, Sydney', lat: -33.88, lng: 151.21 },
    { provider_id: 'ams', display_name: 'Central Station, Amsterdam', lat: 52.38, lng: 4.9 },
  ],
  provenance: [{ source_id: 'a', name: 'Central Station', day: 1 }],
}

describe('PlaceList', () => {
  it('reports which candidate the user picked', async () => {
    const onResolve = vi.fn()
    render(<PlaceList places={[base]} onResolve={onResolve} onDelete={vi.fn()} />)

    await userEvent.click(screen.getByRole('button', { name: 'Central Station, Amsterdam' }))

    expect(onResolve).toHaveBeenCalledWith(1, 'ams')
  })

  it('groups by day and hides candidates once resolved', () => {
    const resolved: Place = { ...base, status: 'ok', lat: 1, lng: 1 }
    const later: Place = { ...resolved, id: 2, name: 'Louvre', day: 2 }
    render(<PlaceList places={[resolved, later]} onResolve={vi.fn()} onDelete={vi.fn()} />)

    expect(screen.getByRole('heading', { name: 'Day 1' })).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'Day 2' })).toBeInTheDocument()
    expect(screen.queryByText('Which one did you mean?')).not.toBeInTheDocument()
  })

  it('warns when sources disagree about the day', () => {
    render(<PlaceList places={[{ ...base, day_conflict: true }]} onResolve={vi.fn()} onDelete={vi.fn()} />)
    expect(screen.getByText(/sources disagree/)).toBeInTheDocument()
  })
})
