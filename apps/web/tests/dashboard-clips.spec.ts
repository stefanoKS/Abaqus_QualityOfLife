/**
 * Gate A/C: the dashboard file-document and run lists at every width and in both
 * locales, with long names, filters, pagination and reachable actions.
 *
 * Statuses that need a durable job state are supplied through a read-only
 * response fixture so the layout can be measured without waiting for a solver.
 * A separate test exercises a real manufactured run and proves Diagnostics is
 * reachable without cancelling anything.
 */
import { randomUUID } from 'node:crypto'
import { mkdirSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join, resolve } from 'node:path'
import { expect, test, type Page } from './fixtures'
import type { Job, Revision } from '../src/api'
import { meshAndDeck } from './pipeline'

const LONG_GROUP = '車両シール開発プロジェクト・ドア開口部の接触解析・2026年度後期検証'
const LONG_MODEL = 'フロントドアシール断面・中空リップ付き・材料二層・固定条件検証モデル'
const LONG_RUN = '閉じ方向の準静的接触解析・摩擦係数0.70・節点数37・製造試験用の長い実行名'

const WIDTHS = [
  { width: 1440, height: 900 },
  { width: 1280, height: 720 },
  { width: 720, height: 450 },
  { width: 390, height: 844 },
]

type Box = { x: number; y: number; width: number; height: number; right: number; bottom: number }

/** Fabricated list: four states, long names and enough rows for two pages. */
function rows() {
  const states = ['Running', 'Queued', 'Completed', 'Failed']
  return states.flatMap((status, index) =>
    Array.from({ length: 3 }, (_, copy) => ({
      id: randomUUID(),
      revision: 'revision-1',
      project: 'model-' + index + copy,
      project_name: LONG_MODEL,
      group: LONG_GROUP,
      group_name: LONG_GROUP,
      name: LONG_RUN + ' #' + (index + 1) + '.' + (copy + 1),
      mode: 'ABAQUS',
      status,
      phase:
        status === 'Running'
          ? 'Step 1, increment 4'
          : status === 'Failed'
            ? 'Analysis aborted'
            : 'Queued',
      solver: status === 'Completed' ? 'Succeeded' : status === 'Failed' ? 'Failed' : 'Running',
      extraction: status === 'Completed' ? 'Succeeded' : 'Pending',
      created: 1763900000 - (index * 3 + copy) * 60,
      started: 1763900001,
      ended: status === 'Completed' ? 1763900100 : null,
      step: status === 'Running' ? '2' : null,
      increment: status === 'Running' ? 4 : null,
      step_time: status === 'Running' ? 0.25 : null,
      dimension: '2D',
      number: 1,
      manifest: [],
      cpus: 1,
      model_path: 'C:\\models\\' + LONG_MODEL + '.aqmodel',
      result_file: status === 'Completed' ? 'C:\\models\\' + LONG_RUN + '.aqresult' : null,
      activity: status === 'Running' || status === 'Queued' ? 'active' : 'terminal',
      progress: {
        plan: [{ id: 'closing', role: 'door', name: 'Closing', duration: 1 }],
        total_s: 1,
        active: status === 'Running' ? 0 : null,
        completed: 0,
        percent: status === 'Completed' ? 100 : status === 'Running' ? 24 : 0,
        determinate: status !== 'Failed',
        stage:
          status === 'Completed'
            ? 'complete'
            : status === 'Running'
              ? 'solver'
              : status === 'Queued'
                ? 'queued'
                : 'failed',
        waiting: false,
        complete: status === 'Completed',
        awaiting_extraction: false,
        publication_pending: false,
        failed: status === 'Failed',
        cancelled: false,
        stale: false,
      },
    })),
  )
}

function documentRow(index: number) {
  return {
    id: 'doc-' + index,
    kind: index % 2 ? 'result' : 'model',
    name: index % 2 ? LONG_RUN + '.aqresult' : LONG_MODEL + '.aqmodel',
    path: 'C:\\models with a very long folder\\' + (index % 2 ? LONG_RUN : LONG_MODEL),
    folder: 'C:\\models with a very long folder',
    sha256: 'a'.repeat(64),
    current_sha256: null,
    source: index % 2 ? 'file' : 'draft',
    archived: false,
    missing: false,
    changed: false,
    read_only: false,
    last_used: 1763900000 - index,
    created: 1763900000 - index,
    revision: 'revision-1',
    project: 'model-' + index,
    job: null,
    generation: null,
    input_fingerprint: null,
  }
}

async function mockLists(page: Page, fabricated: ReturnType<typeof rows>) {
  await page.route('**/api/runs/page*', async (route) => {
    const url = new URL(route.request().url())
    const state = url.searchParams.get('state') || ''
    const pageNo = Number(url.searchParams.get('page') || 1)
    const size = Number(url.searchParams.get('page_size') || 10)
    const filtered = state
      ? fabricated.filter((row) => row.status === state)
      : fabricated
    const start = (pageNo - 1) * size
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        items: filtered.slice(start, start + size),
        total: filtered.length,
        page: pageNo,
        page_size: size,
        pages: Math.max(1, Math.ceil(filtered.length / size)),
        active: fabricated.filter((row) => row.activity === 'active').length,
        state,
      }),
    })
  })
  await page.route('**/api/documents*', async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        items: [documentRow(0), documentRow(1)],
        total: 2,
        page: 1,
        page_size: 10,
        pages: 1,
        kind: 'all',
        anchor: null,
      }),
    })
  })
  await page.route('**/api/runs', async (route) => {
    await route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify(fabricated),
    })
  })
}

async function measure(page: Page) {
  return page.evaluate(() => {
    const box = (element: Element | null): Box | null => {
      if (!element) return null
      const rect = element.getBoundingClientRect()
      return {
        x: rect.x,
        y: rect.y,
        width: rect.width,
        height: rect.height,
        right: rect.right,
        bottom: rect.bottom,
      }
    }
    const card = document.querySelector('.run-card') as HTMLElement
    const header = card.querySelector('.card-heading')
    const filters = card.querySelector('.filters') as HTMLElement
    const scroller = card.querySelector('.table-scroll') as HTMLElement
    const listed = [...card.querySelectorAll('tbody tr')] as HTMLElement[]
    const activeRow = listed.find((row) => row.getAttribute('data-run-status') === 'Running')
    const lastRow = listed[listed.length - 1]
    const lastButton = card.querySelector('tbody tr:last-child .run-actions button:last-child')
    return {
      card: box(card),
      header: box(header),
      filters: box(filters),
      activeRow: box(activeRow ?? null),
      lastRow: box(lastRow ?? null),
      lastButton: box(lastButton),
      scroller: box(scroller),
      scrollerScrollWidth: scroller ? scroller.scrollWidth : 0,
      scrollerClientWidth: scroller ? scroller.clientWidth : 0,
      lastButtonReachable: (() => {
        if (!lastButton) return false
        lastButton.scrollIntoView({ block: 'nearest' })
        const rect = lastButton.getBoundingClientRect()
        return rect.top >= 0 && rect.bottom <= window.innerHeight + 1 && rect.width > 0
      })(),
      documentOverflow:
        document.documentElement.scrollWidth - document.documentElement.clientWidth,
      selectBoxes: [...card.querySelectorAll('.filters select')].map((select) => {
        const rect = select.getBoundingClientRect()
        return { left: rect.left, right: rect.right, width: rect.width }
      }),
      tableLabels: [...card.querySelectorAll('.filters select')].map(
        (select) =>
          select.getAttribute('aria-label') ||
          select.closest('label')?.textContent?.trim() ||
          '',
      ),
    }
  })
}

function within(box: Box | null, outer: Box | null) {
  if (!box || !outer) return false
  return box.x >= outer.x - 1 && box.right <= outer.right + 1
}

test('wheel scrolling works over both lists and polling leaves the reader in place', async ({ page }) => {
  const fabricated = rows()
  await mockLists(page, fabricated)
  await page.goto('/#dashboard')
  const dashboard = page.locator('main.dashboard')
  const offset = () => dashboard.evaluate((el) => Math.round(el.scrollTop + window.scrollY))
  for (const width of [1440, 900, 390]) {
    await page.setViewportSize({ width, height: 820 })
    for (const selector of [
      '.file-bar .panel-title',
      '.document-card tbody tr:first-child td:first-child',
      '.run-card tbody tr:nth-child(2) td:first-child',
    ]) {
      const target = dashboard.locator(selector)
      await target.evaluate((el) => el.scrollIntoView({ block: 'center' }))
      await target.hover()
      const before = await offset()
      await page.mouse.wheel(0, 160)
      await expect.poll(offset, { message: `Wheel over ${selector} at ${width}px` })
        .toBeGreaterThan(before + 100)
    }
  }

  await page.setViewportSize({ width: 1440, height: 820 })
  const row = dashboard.locator('tr[data-run-id]').nth(4)
  await row.locator('td').first().click()
  await page.reload()
  await expect(dashboard.locator('tr.focused-row')).toHaveAttribute('data-run-id', fabricated[4].id)
  await expect(row).toBeInViewport()
  const restored = await offset()
  await page.mouse.move(5, 600)
  await page.mouse.wheel(0, -320)
  await expect.poll(offset).toBeLessThan(restored - 200)
  const manual = await offset()
  fabricated[0].progress.percent = 37
  await expect(dashboard.getByTestId('run-percent').first()).toHaveText('37%')
  expect(await offset()).toBe(manual)
})

test('long names and filters never clip at 1440, 1280, 720 or 390 px in either locale', async ({
  page,
}) => {
  const fabricated = rows()
  await mockLists(page, fabricated)

  await mkdirSync(resolve('../../.local/evidence'), { recursive: true })
  const measurements: Record<string, unknown>[] = []
  for (const size of WIDTHS) {
    await page.setViewportSize(size)
    await page.goto('/#dashboard')
    await expect(page.locator('.run-card tbody tr')).toHaveCount(10)
    for (const locale of ['en', 'ja'] as const) {
      const htmlLang = await page.locator('html').getAttribute('lang')
      if (htmlLang !== locale) await page.locator('.lang-button').click()
      await expect(page.locator('.run-card tbody tr')).toHaveCount(10)
      const metrics = await measure(page)
      measurements.push({ ...size, locale, ...metrics })
      const label = `${size.width}x${size.height} ${locale}`
      expect(within(metrics.header, metrics.card), `header ${label}`).toBe(true)
      expect(within(metrics.filters, metrics.card), `filters ${label}`).toBe(true)
      for (const select of metrics.selectBoxes) {
        expect(select.left, `select left ${label}`).toBeGreaterThanOrEqual(metrics.card!.x - 1)
        expect(select.right, `select right ${label}`).toBeLessThanOrEqual(metrics.card!.right + 1)
        expect(select.width, `select width ${label}`).toBeGreaterThan(80)
      }
      expect(within(metrics.activeRow, metrics.card), `active row ${label}`).toBe(true)
      expect(within(metrics.lastRow, metrics.card), `last row ${label}`).toBe(true)
      expect(metrics.documentOverflow, `page overflow ${label}`).toBeLessThanOrEqual(1)
      if (size.width > 760) {
        expect(
          metrics.scrollerScrollWidth,
          `table scroll ${label}`,
        ).toBeLessThanOrEqual(metrics.scrollerClientWidth + 1)
      }
      expect(metrics.lastButtonReachable, `last action ${label}`).toBe(true)
      await page.screenshot({
        path: resolve(`../../.local/evidence/dashboard-${size.width}-${locale}.png`),
      })
    }
  }
  test.info().attach('dashboard-measurements.json', {
    body: JSON.stringify(measurements, null, 2),
    contentType: 'application/json',
  })
  writeFileSync(
    resolve('../../.local/evidence/dashboard-measurements.json'),
    JSON.stringify(measurements, null, 2),
  )
})

test('filtering to an active run reaches Diagnostics and Cancel without cancelling it', async ({
  page,
}) => {
  let cancels = 0
  page.on('request', (request) => {
    if (request.method() === 'POST' && request.url().includes('/cancel')) cancels += 1
  })
  const fabricated = rows()
  await mockLists(page, fabricated)
  await page.route('**/cancel', async (route) => {
    await route.fulfill({ status: 200, contentType: 'application/json', body: '{}' })
  })
  await page.goto('/#dashboard')
  await expect(page.locator('.run-card tbody tr')).toHaveCount(10)

  await page.getByLabel('Filter by status').selectOption('Running')
  await expect(page.locator('.run-card tbody tr')).toHaveCount(3)
  const first = page.locator('.run-card tbody tr').first()
  await expect(first).toHaveAttribute('data-run-status', 'Running')

  const diagnostics = first.getByRole('button', { name: 'Open diagnostics' })
  await diagnostics.focus()
  await page.keyboard.press('Enter')
  await expect(page).toHaveURL(/#diagnostics\//)
  expect(cancels).toBe(0)

  await page.goto('/#dashboard')
  await page.getByLabel('Filter by status').selectOption('Running')
  const cancel = page
    .locator('.run-card tbody tr')
    .first()
    .getByRole('button', { name: 'Cancel job' })
  await cancel.focus()
  await page.keyboard.press('Tab')
  expect(cancels).toBe(0)
  await cancel.click()
  await expect.poll(() => cancels).toBe(1)
})

test('a real manufactured run appears as active and is not cancelled by inspection', async ({
  page,
  request,
}) => {
  const revision: Revision = await (
    await request.post('/api/projects', { data: { name: 'Dashboard active run', example: true } })
  ).json()
  const { deck } = await meshAndDeck(request, revision)
  const folder = join(tmpdir(), 'aqol-dashboard-active-' + randomUUID())
  mkdirSync(folder, { recursive: true })
  const binding = await (
    await request.post('/api/files/model/save', {
      data: { revision: revision.id, path: join(folder, 'active.aqmodel') },
    })
  ).json()
  const submit = async (name: string): Promise<Job> => {
    const response = await request.post('/api/runs', {
      data: {
        revision: revision.id,
        deck: deck.id,
        token: randomUUID(),
        name,
        mode: 'ABAQUS',
        cpus: 1,
        model_path: binding.path,
        model_sha: binding.sha256,
      },
    })
    expect(response.ok()).toBeTruthy()
    return response.json()
  }
  const first = await submit('Dashboard running row')
  await submit('Dashboard queued row')
  await page.setViewportSize({ width: 1440, height: 900 })
  await page.goto('/#dashboard')
  let cancels = 0
  page.on('request', (r) => {
    if (r.method() === 'POST' && r.url().includes('/cancel')) cancels += 1
  })
  const running = page.locator('.run-card tbody tr').filter({ hasText: 'Dashboard running row' })
  await expect(running).toBeVisible()
  await expect(
    page.locator('.run-card tbody tr').filter({ hasText: 'Dashboard queued row' }),
  ).toBeVisible()
  await expect(running.locator('[data-status]')).not.toHaveAttribute('data-status', 'Completed')
  await running.getByRole('button', { name: 'Open diagnostics' }).click()
  await expect(page).toHaveURL(new RegExp('/#diagnostics/' + first.id))
  expect(cancels).toBe(0)
})
