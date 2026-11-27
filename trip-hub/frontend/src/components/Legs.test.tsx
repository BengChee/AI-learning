import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'
import type { Place } from '../api/imports'
import type { Leg } from '../api/transport'
import Legs from './Legs'

afterEach(cleanup)

const place = (id: number, name: string): Place => ({
  id,
  name,
  lat: 0,
  lng: 0,
  status: 'ok',
  day: 1,
  day_conflict: false,
  candidates: [],
  provenance: [],
})

const leg: Leg = {
  from_place_id: 1,
  to_place_id: 2,
  recommended: 'walk',
  rationale: 'Short walk, free.',
  options: [
    { mode: 'walk', distance_m: 1200, duration_s: 900, cost_usd: 0, approximate: false },
    { mode: 'transit', distance_m: 1100, duration_s: 1500, cost_usd: 1.6, approximate: true },
  ],
}

describe('Legs', () => {
  it('shows stop names, options, recommendation and marks transit approximate', () => {
    render(<Legs places={[place(1, 'Louvre'), place(2, 'Eiffel')]} legs={[leg]} />)
    expect(screen.getByText(/Louvre → Eiffel/)).toBeTruthy()
    expect(screen.getByText(/Recommended: walk/)).toBeTruthy()
    expect(screen.getByText('walk: 1.2 km, 15 min, free')).toBeTruthy()
    expect(screen.getByText('transit: 1.1 km, 25 min, $1.60 (approximate)')).toBeTruthy()
  })

  it('renders nothing without legs', () => {
    const { container } = render(<Legs places={[]} legs={[]} />)
    expect(container.textContent).toBe('')
  })
})
