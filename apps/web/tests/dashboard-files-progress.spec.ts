/**
 * Dashboard file documents and simulation runs: independent 10-row pagination,
 * a compact progress readout and bilingual pager labels.
 *
 * The isolated test server seeds document/run rows through the gated
 * /api/test/seed endpoint; no solver is launched by this spec.
 */
import { expect, test } from './fixtures'

async function toEnglish(page) {
  await page.goto('/#dashboard')
  if ((await page.locator('html').getAttribute('lang')) !== 'en') {
    await page.locator('.lang-button').click()
  }
  await expect(page.locator('html')).toHaveAttribute('lang', 'en')
}

test('file documents and runs page independently at ten rows, EN and JA', async ({
  page,
  request,
}) => {
  const seeded = await request.post('/api/test/seed', {
    data: { models: 25, results: 25, runs: 25, running: 2, failed_publication: 1 },
  })
  expect(seeded.ok()).toBeTruthy()
  await toEnglish(page)

  const documents = page.getByTestId('document-list')
  const runs = page.getByTestId('run-list')
  await documents.getByRole('combobox').selectOption('model')
  await documents.getByPlaceholder('Search documents').fill('seed-model')
  await expect(documents.locator('.pager-count')).toContainText('25 items')
  await expect(documents.locator('tbody tr')).toHaveCount(10)
  await expect(documents.locator('.pager-count')).toContainText('Page 1 of 3')

  await documents.getByTestId('documents-pager-next').click()
  await expect(documents.locator('.pager-count')).toContainText('Page 2 of 3')
  await expect(documents.locator('tbody tr')).toHaveCount(10)
  // Independent pagination: the runs list is still on its first page.
  await expect(runs.locator('.pager-count')).toContainText('Page 1 of')
  await documents.getByTestId('documents-pager-next').click()
  await expect(documents.locator('.pager-count')).toContainText('Page 3 of 3')
  await expect(documents.locator('tbody tr')).toHaveCount(5)

  // Result files have their own page state and type filter.
  await documents.getByRole('combobox').selectOption('result')
  await documents.getByPlaceholder('Search documents').fill('seed-result')
  await expect(documents.locator('.pager-count')).toContainText('Page 1 of 3')
  await expect(documents.locator('tbody tr')).toHaveCount(10)

  // Runs: 25 seeded plus live rows; each page holds ten rows, and the live rows
  // expose a percentage and stage even after the list moved to page 2.
  await expect(runs.locator('tbody tr')).toHaveCount(10)
  // The indicator counts every active run, not only the visible page. Older
  // specs may still have a manufactured run in flight, so require at least the
  // two live rows this test seeded.
  const activeText = (await runs.getByTestId('active-run-count').textContent()) ?? ''
  expect(Number.parseInt(activeText, 10)).toBeGreaterThanOrEqual(2)
  await runs.getByTestId('runs-pager-next').click()
  await expect(runs.locator('.pager-count')).toContainText('Page 2 of')
  await expect(runs.locator('tbody tr')).toHaveCount(10)
  // Document paging was not reset by run paging.
  await expect(documents.locator('.pager-count')).toContainText('Page 1 of 3')

  // The seeded live rows show 24% and a solver stage; completed rows show 100%.
  await runs.getByRole('combobox').selectOption('Running')
  await expect(runs.locator('tbody tr')).toHaveCount(2)
  await expect(runs.getByTestId('run-percent').first()).toHaveText('24%')
  await expect(runs.getByTestId('run-progress-compact').first()).toContainText('Solving')
  await runs.getByRole('combobox').selectOption('Completed')
  await expect(runs.getByTestId('run-percent').first()).toHaveText('100%')
  // A publication failure stays at 99% and exposes the retry action.
  const failedRow = runs.locator('tr').filter({ hasText: 'Failed publication 00' })
  await expect(failedRow).toBeVisible()
  await expect(failedRow.getByTestId('run-percent')).toHaveText('99%')
  await expect(failedRow.getByTestId('retry-saving')).toBeVisible()

  // Diagnostics shows the same server summary for a live run, including after a
  // reload with the workspace closed.
  const live = await (await request.get('/api/runs/page?state=Running')).json()
  const liveRow = live.items[0] as { id: string }
  await page.goto('/#diagnostics/' + liveRow.id)
  await expect(page.getByRole('progressbar')).toHaveAttribute('aria-valuenow', '24')
  await expect(page.getByTestId('progress-stage')).toHaveText('Solving')
  await page.reload()
  await expect(page.getByRole('progressbar')).toHaveAttribute('aria-valuenow', '24')

  await page.goto('/#dashboard')
  await expect(page.getByTestId('document-list')).toBeVisible()

  // Japanese labels remain readable at a compact width; controls stay reachable.
  await page.locator('.lang-button').click()
  await expect(page.locator('html')).toHaveAttribute('lang', 'ja')
  await page.setViewportSize({ width: 390, height: 844 })
  const docPager = documents.getByTestId('documents-pager-next')
  await docPager.scrollIntoViewIfNeeded()
  await expect(docPager).toBeVisible()
  const runPager = runs.getByTestId('runs-pager-next')
  await runPager.scrollIntoViewIfNeeded()
  await expect(runPager).toBeVisible()
})

test('real STA text replays to 75% and 49% in Dashboard and Diagnostics', async ({
  page,
  request,
}) => {
  await request.post('/api/test/seed', { data: { running: 2 } })
  const live = await (await request.get('/api/runs/page?state=Running&page_size=10')).json()
  const ids = live.items.map((row: { id: string }) => row.id).slice(0, 2)
  expect(ids).toHaveLength(2)
  const header =
    ' STEP  INC ATT SEVERE EQUIL TOTAL TOTAL STEP INC OF DOF IF\r\n' +
    ' DISCON ITERS ITERS TIME/ TIME/LPF TIME/LPF MONITOR RIKS\r\n ITERS FREQ\r\n'
  const plan = [
    { name: 'Body seating', role: 'body', duration_s: 0.5 },
    { name: 'Closing', role: 'door', duration_s: 0.5 },
  ]
  const first = await request.post('/api/test/replay-sta', {
    data: {
      job: ids[0],
      plan,
      sta: header + '1 12 1 0 2 2 0.500 0.500 0.020\n2 26 1 1 0 1 0.760 0.260 0.02000\n',
    },
  })
  expect(first.ok()).toBeTruthy()
  expect((await first.json()).progress.percent).toBe(75)
  const widePlan = [
    { name: 'Body seating', role: 'body', duration_s: 2.0 },
    { name: 'Closing', role: 'door', duration_s: 8.0 },
  ]
  const second = await request.post('/api/test/replay-sta', {
    data: {
      job: ids[1],
      plan: widePlan,
      sta: header + '2 4 1 0 1 1 5.000 3.000 0.020\n',
    },
  })
  expect((await second.json()).progress.percent).toBe(49)

  await toEnglish(page)
  const runs = page.getByTestId('run-list')
  await runs.getByRole('combobox').selectOption('Running')
  const row75 = runs.locator(`tr[data-run-id="${ids[0]}"]`)
  const row49 = runs.locator(`tr[data-run-id="${ids[1]}"]`)
  await expect(row75.getByTestId('run-percent')).toHaveText('75%')
  await expect(row49.getByTestId('run-percent')).toHaveText('49%')

  await page.goto('/#diagnostics/' + ids[0])
  await expect(page.getByRole('progressbar')).toHaveAttribute('aria-valuenow', '75')
  await page.reload()
  await expect(page.getByRole('progressbar')).toHaveAttribute('aria-valuenow', '75')
  await page.goto('/#results/' + ids[0])
  await expect(page.getByTestId('results-percent')).toHaveText('75%')
  await page.reload()
  await expect(page.getByTestId('results-percent')).toHaveText('75%')
  // Keep the Results screen open through the engineer's two one-second steps.
  const nativePlan = [
    { name: 'Body seating', role: 'body', duration_s: 1 },
    { name: 'Closing', role: 'door', duration_s: 1 },
  ]
  const cutback = await request.post('/api/test/replay-sta', {
    data: { job: ids[0], plan: nativePlan,
      sta: header + '2 44 1 0 2 2 1.62 0.620 0.02000\r\n2 45 1U 1 1 2 1.62 0.620 0.02000\r\n' },
  })
  expect((await cutback.json()).sample.increment).toBe(44)
  await expect(page.getByTestId('results-percent')).toHaveText('80%')
  const running = await (await request.get('/api/jobs/' + ids[0])).json()
  await page.goto('/#workspace/' + running.revision)
  await page.locator('[data-stage="results"]').click()
  await expect(page.locator('.result-link').filter({ hasText: running.name }).first()).toContainText('80%')
  await page.goto('/#diagnostics/' + ids[1])
  await expect(page.getByRole('progressbar')).toHaveAttribute('aria-valuenow', '49')
})

test('seeded page two stays steady while a new run is inserted', async ({ page, request }) => {
  await toEnglish(page)
  const runs = page.getByTestId('run-list')
  await runs.getByRole('combobox').selectOption('Completed')
  const before = await runs.locator('.pager-count').textContent()
  const anchorMatch = before?.match(/Page\s+1/i)
  expect(anchorMatch).toBeTruthy()
  // Page 2 is pinned to the first page's newest timestamp. Insert a newer run
  // and verify page 2 still starts at the same total rather than shifting.
  await runs.getByTestId('runs-pager-next').click()
  await expect(runs.locator('.pager-count')).toContainText('Page 2 of')
  const second = await runs.locator('.pager-count').textContent()
  await request.post('/api/test/seed', { data: { runs: 1 } })
  await page.waitForTimeout(300)
  await expect(runs.locator('.pager-count')).toHaveText(second ?? '')
})
