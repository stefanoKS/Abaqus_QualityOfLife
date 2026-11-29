import { expect, test } from './fixtures'
import { meshAndDeck, meshAndFixture } from './pipeline'
import type { Revision } from '../src/api'

/**
 * Assembly diagnostics: a horizontal movement is not a hold, a stale assessment
 * belongs to the previous configuration, and the overlay's witness coordinates
 * are the measured ones. These exercise the real API, worker and viewport.
 */

async function twoPanel(
  request: import('@playwright/test').APIRequestContext,
  name: string,
) {
  return (await (
    await request.post('/api/projects', {
      data: { name, example: true, template: 'two-panel' },
    })
  ).json()) as Revision
}

async function saveMotion(
  request: import('@playwright/test').APIRequestContext,
  revision: Revision,
  mutate: (setup: Revision['setup']) => void,
) {
  const setup = structuredClone(revision.setup)
  mutate(setup)
  return (await (
    await request.put('/api/projects/' + revision.project, {
      data: { base: revision.id, setup },
    })
  ).json()) as Revision
}

test('a horizontal stroke is displayed as movement, not as a hold', async ({
  page,
  request,
}) => {
  let revision = await twoPanel(request, 'Horizontal diagnostics')
  revision = await saveMotion(request, revision, (setup) => {
    setup.motion.stroke = 10
    setup.motion.angle = 0
    setup.motion.body.stroke = 0
  })
  await meshAndFixture(request, revision)
  await page.goto('/#workspace/' + revision.id)
  await page
    .getByRole('navigation', { name: 'Workflow' })
    .getByRole('button', { name: 'Motion' })
    .click()
  const panel = page.getByTestId('assembly-diagnostics')
  await expect(panel).toHaveAttribute('data-state', 'measured')
  const door = page.getByTestId('assembly-door')
  await expect(door).toContainText('ΔX +10.000 mm · ΔY +0.000 mm')
  await expect(door).toContainText('Moving')
  await expect(door).not.toContainText('Hold (assembled position)')
  // The body is a true hold and is labelled as one.
  await expect(page.getByTestId('assembly-body')).toContainText(
    'Hold (assembled position)',
  )

  await page.locator('.lang-button').click()
  await expect(door).toContainText('移動中')
  await expect(door).toContainText('ΔX +10.000 mm')
})

test('a pending edit marks the previous assessment stale instead of current', async ({
  page,
  request,
}) => {
  const revision = await twoPanel(request, 'Stale diagnostics')
  await meshAndFixture(request, revision)
  await page.goto('/#workspace/' + revision.id)
  await page
    .getByRole('navigation', { name: 'Workflow' })
    .getByRole('button', { name: 'Motion' })
    .click()
  await expect(page.getByTestId('assembly-diagnostics')).toHaveAttribute(
    'data-state',
    'measured',
  )
  // Hold the automatic write so the previous assessment stays on screen while
  // the draft is different. It must be marked as belonging to the old setup.
  await page.route('**/api/projects/*', (route) =>
    route.request().method() === 'PUT' ? route.abort() : route.continue(),
  )
  const stroke = page.getByLabel('Door panel stroke (mm)')
  await stroke.fill('4')
  await stroke.press('Tab')
  await expect(page.getByTestId('assembly-diagnostics')).toHaveAttribute(
    'data-state',
    'stale',
  )
  await expect(page.getByTestId('assembly-stale')).toContainText(
    'previous saved configuration',
  )
  // No measured number from the previous configuration is presented as current.
  await expect(page.getByTestId('assembly-door')).toHaveCount(0)
})

test('rapid motion edits settle on the newest assessment', async ({ page, request }) => {
  const revision = await twoPanel(request, 'Rapid motion edits')
  await meshAndFixture(request, revision)
  await page.goto('/#workspace/' + revision.id)
  await page
    .getByRole('navigation', { name: 'Workflow' })
    .getByRole('button', { name: 'Motion' })
    .click()
  const stroke = page.getByLabel('Door panel stroke (mm)')
  await expect(stroke).toHaveValue('10')
  await stroke.fill('3')
  await stroke.press('Tab')
  await stroke.fill('7')
  await stroke.press('Tab')
  const door = page.getByTestId('assembly-door')
  // The final assessment belongs to the 7 mm stroke, never a late 3 mm or the
  // original 10 mm response.
  await expect(door).toContainText('ΔY -7.000 mm', { timeout: 20000 })
  await expect(door).toContainText('7.000 mm · -90.000°')
  await expect(door).not.toContainText('ΔY -10.000 mm')
})

test('a late readiness response cannot overwrite the newest assessment', async ({
  page,
  request,
}) => {
  const revision = await twoPanel(request, 'Out of order readiness')
  await meshAndFixture(request, revision)
  let calls = 0
  await page.route('**/readiness', async (route) => {
    calls += 1
    // The first response belongs to the pre-edit revision. Hold it until the
    // edited revision has already been assessed and displayed.
    if (calls === 1) await new Promise((resolve) => setTimeout(resolve, 2500))
    try {
      const response = await route.fetch()
      await route.fulfill({ response })
    } catch {
      // The page legitimately aborted the obsolete request; nothing to deliver.
    }
  })
  await page.goto('/#workspace/' + revision.id)
  await page
    .getByRole('navigation', { name: 'Workflow' })
    .getByRole('button', { name: 'Motion' })
    .click()
  const stroke = page.getByLabel('Door panel stroke (mm)')
  await stroke.fill('7')
  await stroke.press('Tab')
  const door = page.getByTestId('assembly-door')
  await expect(door).toContainText('ΔY -7.000 mm', { timeout: 20000 })
  // The delayed first response (10 mm stroke) must never replace this.
  await page.waitForTimeout(1000)
  await expect(door).toContainText('ΔY -7.000 mm')
  await expect(door).not.toContainText('ΔY -10.000 mm')
})

test('the diagnostic overlay uses the measured witness coordinates', async ({
  page,
  request,
}) => {
  const revision = await twoPanel(request, 'Diagnostic overlay')
  await meshAndDeck(request, revision)
  await page.goto('/#workspace/' + revision.id)
  await page
    .getByRole('navigation', { name: 'Workflow' })
    .getByRole('button', { name: 'Motion' })
    .click()
  await expect(page.getByTestId('assembly-diagnostics')).toHaveAttribute(
    'data-state',
    'measured',
  )
  const viewport = page.locator('.seal-vtk-host')
  const points = JSON.parse((await viewport.getAttribute('data-diagnostic-points')) ?? '[]')
  const vectors = JSON.parse((await viewport.getAttribute('data-diagnostic-vectors')) ?? '[]')
  expect(points.length).toBeGreaterThan(0)
  expect(vectors.length).toBeGreaterThan(0)
  const projection = JSON.parse((await viewport.getAttribute('data-projection')) ?? 'null')
  expect(projection).not.toBeNull()
  const project = (x: number, y: number) => {
    const [ox, oy] = projection.origin
    return [
      ox + projection.ax[0] * x + projection.ay[0] * y,
      oy + projection.ax[1] * x + projection.ay[1] * y,
    ]
  }
  const screen = JSON.parse(
    (await viewport.getAttribute('data-diagnostic-screen')) ?? '[]',
  )
  const witness = points.find((point: { tone: string }) => point.tone === 'clearance')
  expect(witness).toBeTruthy()
  const projected = project(witness.at[0], witness.at[1])
  const rendered = screen[points.indexOf(witness)]
  // The renderer projects with the same affine basis it publishes for picking.
  expect(Math.abs(projected[0] - rendered[0])).toBeLessThan(1.01)
  expect(Math.abs(projected[1] - rendered[1])).toBeLessThan(1.01)
  // The motion vector starts at that witness and ends at witness + delta.
  const motion = vectors.find((vector: { tone: string }) => vector.tone === 'motion')
  expect(motion).toBeTruthy()
  expect(motion.from).toEqual(witness.at)
  expect(motion.to[0]).toBeCloseTo(witness.at[0] + 0, 6)
  expect(motion.to[1]).toBeCloseTo(witness.at[1] - 10, 6)
})
