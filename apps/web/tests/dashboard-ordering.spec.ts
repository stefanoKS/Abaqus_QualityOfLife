/**
 * Dashboard request ordering.
 *
 * A filter change, a poll and a page clamp can overlap. Each list must keep its
 * own request identity: an older response may never repaint a newer selection or
 * rewind the page. The API is answered from in-test fixtures so a delayed
 * response can be released deliberately, in a chosen order.
 */
import { expect, test, type Page } from './fixtures'

type Gate = { promise: Promise<void>; release: () => void }

function gate(): Gate {
  let release = () => {}
  const promise = new Promise<void>((resolve) => {
    release = resolve
  })
  return { promise, release }
}

function documentPage(name: string) {
  return {
    items: [
      {
        id: 'doc-' + name,
        kind: 'model',
        name,
        path: 'C:\\models\\' + name,
        folder: 'C:\\models',
        sha256: 'a'.repeat(64),
        current_sha256: null,
        source: 'file',
        archived: false,
        missing: false,
        changed: false,
        read_only: false,
        last_used: 1763900000,
        created: 1763900000,
        revision: 'revision-1',
        project: 'model-1',
        job: null,
        generation: null,
        input_fingerprint: null,
      },
    ],
    total: 1,
    page: 1,
    page_size: 10,
    pages: 1,
    kind: 'all',
    anchor: null,
  }
}

function runPage(status: string) {
  return {
    items: [
      {
        id: 'run-' + status,
        revision: 'revision-1',
        project: 'model-1',
        project_name: 'Ordering model',
        name: status + ' run',
        mode: 'ABAQUS',
        status,
        phase: status === 'Running' ? 'Step 1, increment 4' : 'Input ready',
        solver: status === 'Running' ? 'Running' : 'Succeeded',
        extraction: 'Pending',
        created: 1763900000,
        started: 1763900001,
        ended: null,
        step: '1',
        increment: status === 'Running' ? 4 : null,
        step_time: status === 'Running' ? 0.25 : null,
        dimension: '2D',
        number: 1,
        manifest: [],
        cpus: 1,
        model_path: 'C:\\models\\ordering.aqmodel',
        result_file: null,
        output_dir: 'C:\\models',
        progress: {
          plan: [{ id: 'closing', role: 'door', name: 'Closing', duration: 1 }],
          total_s: 1,
          active: status === 'Running' ? 0 : null,
          completed: 0,
          percent: status === 'Running' ? 24 : 0,
          determinate: true,
          stage: status === 'Running' ? 'solver' : 'queued',
          waiting: false,
          complete: false,
          awaiting_extraction: false,
          publication_pending: false,
          failed: false,
          cancelled: false,
          stale: false,
        },
      },
    ],
    total: 1,
    page: 1,
    page_size: 10,
    pages: 1,
    active: status === 'Running' ? 1 : 0,
    state: status,
  }
}

async function openDashboard(page: Page) {
  await page.goto('/#dashboard')
  await expect(page.getByTestId('document-list')).toBeVisible()
  await expect(page.getByTestId('run-list')).toBeVisible()
}

test('a delayed document response cannot replace a newer search', async ({ page }) => {
  await openDashboard(page)
  const slowStarted = gate()
  const slowRelease = gate()
  await page.route('**/api/documents*', async (route) => {
    const url = new URL(route.request().url())
    const search = url.searchParams.get('search') || ''
    if (search === 'slow') {
      slowStarted.release()
      await slowRelease.promise
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(documentPage('slow-result.aqmodel')),
      })
      return
    }
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify(documentPage((search || 'all') + '-result.aqmodel')),
    })
  })

  const documents = page.getByTestId('document-list')
  const search = documents.getByPlaceholder('Search documents')
  await search.fill('slow')
  await slowStarted.promise
  await search.fill('fast')
  await expect(documents.getByText('fast-result.aqmodel')).toBeVisible()

  // The older response arrives last. It must be discarded, not repaint the list.
  slowRelease.release()
  await page.waitForTimeout(300)
  await expect(documents.getByText('slow-result.aqmodel')).toHaveCount(0)
  await expect(documents.getByText('fast-result.aqmodel')).toBeVisible()
  await expect(search).toHaveValue('fast')
})

test('a delayed run-status response cannot replace a newer filter', async ({ page }) => {
  await openDashboard(page)
  const runningStarted = gate()
  const runningRelease = gate()
  await page.route('**/api/runs/page*', async (route) => {
    const url = new URL(route.request().url())
    const state = url.searchParams.get('state') || ''
    if (state === 'Running') {
      runningStarted.release()
      await runningRelease.promise
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(runPage('Running')),
      })
      return
    }
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify(runPage(state || 'Queued')),
    })
  })

  const runs = page.getByTestId('run-list')
  const filter = runs.getByRole('combobox')
  await filter.selectOption('Running')
  await runningStarted.promise
  await filter.selectOption('Completed')
  await expect(runs.getByText('Completed run')).toBeVisible()

  runningRelease.release()
  await page.waitForTimeout(300)
  await expect(runs.getByText('Running run')).toHaveCount(0)
  await expect(runs.getByText('Completed run')).toBeVisible()
  await expect(filter).toHaveValue('Completed')
})

test('a stale clamp response cannot move the page of a newer selection', async ({ page }) => {
  const pageTwoStarted = gate()
  const pageTwoRelease = gate()
  await page.route('**/api/documents*', async (route) => {
    const url = new URL(route.request().url())
    const requested = Number(url.searchParams.get('page') || 1)
    const search = url.searchParams.get('search') || ''
    if (requested === 2 && !search) {
      pageTwoStarted.release()
      await pageTwoRelease.promise
      // A three-page index has shrunk to one page while this response was in
      // flight. It belongs to the discarded request and must not clamp the view.
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ ...documentPage('stale-page-two.aqmodel'), pages: 1 }),
      })
      return
    }
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({ ...documentPage('live.aqmodel'), pages: 3 }),
    })
  })
  await page.goto('/#dashboard')
  const documents = page.getByTestId('document-list')
  await expect(documents.locator('.pager-count')).toContainText('Page 1 of 3')
  await page.getByTestId('documents-pager-next').click()
  await pageTwoStarted.promise

  // Moving the search resets to page 1 and starts a newer request. It resolves
  // first with a three-page result.
  const search = documents.getByPlaceholder('Search documents')
  await search.fill('newer')
  await expect(documents.locator('.pager-count')).toContainText('Page 1 of 3')

  pageTwoRelease.release()
  await page.waitForTimeout(300)
  await expect(documents.locator('.pager-count')).toContainText('Page 1 of 3')
  await expect(search).toHaveValue('newer')
})
