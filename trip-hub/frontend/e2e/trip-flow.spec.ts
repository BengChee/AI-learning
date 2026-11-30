import { expect, test } from '@playwright/test'

test('sample, three-source import, routes, bookings, expenses and run history', async ({ page, request }, testInfo) => {
  const errors: string[] = []
  page.on('pageerror', error => errors.push(error.message))
  page.on('console', message => {
    if (message.type() === 'error' || message.type() === 'warning') errors.push(message.text())
  })
  if (!process.env.LIVE_TILES) {
    await page.route('https://*.tile.openstreetmap.org/**', route => route.fulfill({
      contentType: 'image/png',
      body: Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVQIHWP4z8DwHwAFgAI/ScLbtAAAAABJRU5ErkJggg==', 'base64'),
    }))
  }
  await test.step('Concurrent fixture requests preserve committed trips', async () => {
    const api = 'http://127.0.0.1:8011'
    const responses = await Promise.all(Array.from({ length: 6 }, (_, index) =>
      request.post(`${api}/trips`, { data: { name: `Concurrency probe ${index}`, home_currency: 'EUR' } }),
    ))
    for (const response of responses) expect(response.status()).toBe(201)
    const trips = await Promise.all(responses.map(response => response.json() as Promise<{ id: number }>))
    expect(new Set(trips.map(trip => trip.id)).size).toBe(6)
    for (const trip of trips) {
      expect((await request.get(`${api}/trips/${trip.id}/runs`)).status()).toBe(200)
      expect((await request.delete(`${api}/trips/${trip.id}`)).status()).toBe(204)
    }
  })
  await page.goto('/')
  await page.getByRole('button', { name: 'Open Paris weekend (sample)' }).click()
  await expect(page.getByText('Total: 690.00 EUR')).toBeVisible()
  await expect(page.getByText(/No imports yet/)).toBeVisible()

  await test.step('Import three sources into a new trip', async () => {
    const library = page.getByRole('complementary', { name: 'Trip library' })
    await library.getByLabel('Name', { exact: true }).fill('Paris demo')
    await library.getByLabel('Region', { exact: true }).fill('Paris, France')
    await library.getByLabel('Currency', { exact: true }).fill('EUR')
    await library.getByRole('button', { name: 'Add trip', exact: true }).click()
    await page.getByRole('button', { name: 'Open Paris demo', exact: true }).click()
    await page.getByLabel('Source 1', { exact: true }).fill('Day 1: Eiffel Tower, Arc de Triomphe. Day 2: Louvre Museum, Notre-Dame Cathedral, Luxembourg Gardens.')
    await page.getByRole('button', { name: 'Add another source' }).click()
    await page.getByLabel('Source 2', { exact: true }).fill('Paris notes: Louvre Museum and Eiffel Tower; Notre-Dame Cathedral, Arc de Triomphe, Luxembourg Gardens.')
    await page.getByRole('button', { name: 'Add another source' }).click()
    await page.getByLabel('Source 3', { exact: true }).fill('Paris | Eiffel Tower | Louvre Museum | Arc de Triomphe | Luxembourg Gardens | Notre-Dame Cathedral')
    await page.getByRole('button', { name: 'Import places', exact: true }).click()
    await expect(page.getByText(/Imported 5 places from 3 sources/)).toBeVisible()
    await expect(page.locator('.leaflet-overlay-pane path')).toHaveCount(5)
    await expect(page.getByRole('heading', { name: 'browser-fixture (not a live model)' })).toBeVisible()
  })

  await test.step('Compare every order and switch transport routes', async () => {
    for (const name of ['Eiffel Tower', 'Arc de Triomphe', 'Louvre Museum', 'Notre-Dame Cathedral', 'Luxembourg Gardens']) {
      await page.getByRole('checkbox', { name, exact: true }).check()
    }
    await page.getByLabel('Starting place').selectOption({ label: 'Eiffel Tower' })
    await page.getByRole('button', { name: 'Find top 3 routes' }).click()
    await expect(page.getByRole('heading', { name: 'Route 3', exact: true })).toBeVisible()
    await expect(page.getByText(/24.*orders/)).toBeVisible()
    const transport = page.getByRole('region', { name: 'Getting around' })
    await page.getByRole('button', { name: 'Show transport for Route 1' }).click()
    await expect(transport.getByText(/Recommended:/).first()).toBeVisible()
    const first = await transport.innerText()
    await page.getByRole('button', { name: 'Show transport for Route 2' }).click()
    await expect(transport.getByText(/Recommended:/).first()).toBeVisible()
    expect(await transport.innerText()).not.toBe(first)
    await expect(page.getByRole('button', { name: 'Show transport for Route 2' })).toHaveAttribute('aria-pressed', 'true')
    await page.getByRole('button', { name: 'Use itinerary order' }).click()
  })

  await test.step('Booking changes immediately update the budget', async () => {
    const bookings = page.getByRole('region', { name: 'Bookings', exact: true })
    const expenses = page.getByRole('region', { name: 'Expenses', exact: true })
    for (const confirmation of ['Demo flight London to Paris, 14 May 2027, total EUR 180', 'Demo hotel Paris, 14-16 May 2027, total EUR 420']) {
      await bookings.getByLabel('Paste a confirmation').fill(confirmation)
      await bookings.getByRole('button', { name: 'Add booking', exact: true }).click()
      await expect(bookings.getByText(confirmation.includes('hotel') ? 'hotel: Demo Hotel' : 'flight: Demo Air', { exact: true })).toBeVisible()
    }
    await expect(expenses.getByText('Total: 600.00 EUR')).toBeVisible()
    await expenses.getByLabel('Description').fill('Museum tickets')
    await expenses.getByLabel('Amount').fill('50')
    await expenses.getByRole('button', { name: 'Add expense', exact: true }).click()
    await expect(expenses.getByText('Total: 650.00 EUR')).toBeVisible()
    await bookings.getByRole('button', { name: 'Edit', exact: true }).first().click()
    await bookings.getByLabel('Cost', { exact: true }).fill('200')
    await bookings.getByRole('button', { name: 'Save', exact: true }).click()
    await expect(expenses.getByText('Total: 670.00 EUR')).toBeVisible()
  })

  await test.step('Responsive workspace retains its content', async () => {
    for (const width of [1440, 1024, 768, 320]) {
      await page.setViewportSize({ width, height: 1000 })
      await page.getByRole('heading', { name: 'Import run history' }).scrollIntoViewIfNeeded()
      await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth)).toBe(true)
      await page.screenshot({ path: testInfo.outputPath(`workspace-${width}.png`), fullPage: true })
    }
  })
  expect(errors).toEqual([])
})
