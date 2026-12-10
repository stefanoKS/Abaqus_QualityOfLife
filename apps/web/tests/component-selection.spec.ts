import { expect, test, type Page } from './fixtures'
import { meshAndFixture } from './pipeline'
import { registerTestMaterials } from './libraryFixture'
import { saveRevision } from './save'
import type { Revision } from '../src/api'
import type { Display } from '../src/viewportModel'

async function encloseDrawing(page: Page) {
  const viewport = page.getByRole('application')
  await page.getByRole('button', { name: 'Fit and reset view' }).click()
  const box = (await viewport.boundingBox())!
  // Drag up and left to exercise rectangle normalization.
  await page.mouse.move(box.x + box.width - 2, box.y + box.height - 2)
  await page.mouse.down()
  await page.mouse.move(box.x + 2, box.y + 2, { steps: 8 })
  await page.mouse.up()
}

function screenPoint(page: Page, x: number, y: number) {
  return page.locator('.seal-vtk-host').evaluate((host, [x, y]) => {
    const r = host.getBoundingClientRect()
    const { origin, ax, ay } = JSON.parse(host.dataset.projection!)
    return { x: r.left + origin[0] + x * ax[0] + y * ay[0], y: r.top + origin[1] + x * ax[1] + y * ay[1] }
  }, [x, y])
}

test('box selection assigns one role to enclosed visible components and Properties renames a single part', async ({ page, request }) => {
  const model: Revision = await (await request.post('/api/projects', { data: { name: 'Selection test', example: true } })).json()
  await page.goto('/#workspace/' + model.project)
  const boxTool = page.getByRole('button', { name: 'Box select components' })
  await expect(boxTool).toHaveAttribute('aria-pressed', 'true')
  await page.getByLabel('Box selection rule').selectOption('enclosed')
  await encloseDrawing(page)
  const count = model.setup.components.length
  expect(count).toBeGreaterThan(1)
  await expect(page.getByRole('heading', { name: count + ' components selected' })).toBeVisible()
  await expect(page.locator('.tree-row.current')).toHaveCount(count)
  await expect(page.getByLabel('Engineering role')).toHaveValue('')
  await page.getByLabel('Engineering role').selectOption('vehicle_body')
  await saveRevision(page)
  const current = async () => (await (await request.get('/api/workspace/' + model.project)).json()) as Revision
  expect((await current()).setup.components.map((c) => c.role)).toEqual(Array(count).fill('vehicle_body'))
  const rows = page.locator('.tree-row')
  // Cut across a visible component, leaving half its geometry outside the box.
  const display: Display = await (await request.post('/api/display', { data: model.setup })).json()
  const xs = display.primitives.filter((p) => p.component === model.setup.components[0].id)
    .flatMap((p) => p.points.map((point) => point[0]))
  expect(Math.max(...xs)).toBeGreaterThan(Math.min(...xs))
  const rect = await page.locator('.seal-vtk-host').evaluate((host, x) => {
    const bounds = host.getBoundingClientRect()
    const { origin, ax } = JSON.parse(host.dataset.projection!)
    return { x0: bounds.left + 1, y0: bounds.top + 1,
      x1: bounds.left + origin[0] + ax[0] * x, y1: bounds.bottom - 1 }
  }, (Math.min(...xs) + Math.max(...xs)) / 2)
  await page.mouse.move(rect.x0, rect.y0)
  await page.mouse.down()
  await page.mouse.move(rect.x1, rect.y1, { steps: 8 })
  await page.mouse.up()
  await expect(rows.first()).not.toHaveClass(/current/)
  await rows.first().locator('button[aria-pressed]').click()
  await encloseDrawing(page)
  await expect(page.locator('.tree-row.current')).toHaveCount(count - 1)
  await rows.nth(1).locator('.tree-item').click()
  const name = page.getByLabel('Component name', { exact: true })
  await name.fill('Door A')
  await name.press('Enter')
  await saveRevision(page)
  await expect(rows.nth(1).locator('.tree-label')).toHaveText('Door A')
  await name.fill('Cancelled name')
  await name.press('Escape')
  await expect(name).toHaveValue('Door A')
  expect((await current()).setup.components[1].id).toBe(model.setup.components[1].id)
  // An older bookmark resolves to the current editable document.
  await page.goto('/#workspace/' + model.id)
  await expect(page).toHaveURL(new RegExp(model.project + '$'))
  await expect(rows.nth(1).locator('.tree-label')).toHaveText('Door A')
  await expect(page.locator('.crumb')).not.toContainText('Revision')
})

test('crossing selects edges and filled faces, and Ctrl combines boxes, viewport picks and tree picks', async ({ page, request }) => {
  const model: Revision = await (await request.post('/api/projects', { data: { name: 'Crossing selection', example: true } })).json()
  await page.goto('/#workspace/' + model.project)
  const tool = page.getByRole('button', { name: 'Box select components' })
  await expect(tool).toHaveAttribute('aria-pressed', 'true')
  const mode = page.getByLabel('Box selection rule')
  await expect(mode).toHaveValue('crossing')
  await page.getByRole('button', { name: 'Fit and reset view' }).click()
  const at = (x: number, y: number) => screenPoint(page, x, y)
  async function smallBox(x: number, y: number) {
    const point = await at(x, y)
    await page.mouse.move(point.x + 5, point.y + 4)
    await page.mouse.down()
    await page.mouse.move(point.x - 5, point.y - 4, { steps: 4 })
    await page.mouse.up()
  }
  const selected = page.locator('.tree-row.current')
  const panelY = 14 + model.setup.motion.offset
  // Both endpoints of the panel are outside this box.
  await smallBox(0, panelY)
  await expect(selected).toHaveCount(1)
  await expect(selected).toContainText('Closing panel')
  await page.keyboard.down('Control')
  await smallBox(0, 1.5) // wholly inside the solid mounting foot
  await expect(selected).toHaveCount(2)
  await smallBox(0, 1.5) // additive boxes retain previous hits
  await expect(selected).toHaveCount(2)
  const panel = await at(0, panelY)
  await page.mouse.click(panel.x, panel.y)
  await expect(selected).toHaveCount(1)
  await page.mouse.click(panel.x, panel.y)
  await expect(selected).toHaveCount(2)
  await page.keyboard.up('Control')
  await smallBox(0, 7) // inside the cavity, clear of all material
  await expect(selected).toHaveCount(0)
  const rows = page.locator('.tree-row .tree-item')
  await rows.first().click()
  await rows.nth(1).click({ modifiers: ['Control'] })
  await expect(selected).toHaveCount(2)
  await rows.first().click({ modifiers: ['Control'] })
  await expect(selected).toHaveCount(1)
  await expect(selected).toContainText('Closing panel')
  await tool.click()
  const foot = await at(0, 1.5)
  await page.keyboard.down('Control')
  await page.mouse.click(foot.x, foot.y)
  await page.keyboard.up('Control')
  await expect(selected).toHaveCount(2)
  await tool.click()
  await expect(selected).toHaveCount(2)
  await page.locator('.lang-button').click()
  const japaneseMode = page.getByLabel('矩形選択の判定')
  await expect(japaneseMode).toHaveValue('crossing')
  await japaneseMode.selectOption({ label: '完全に囲む' })
  await expect(selected).toHaveCount(2)
})

test('Materials applies one library card across parts and preserves empty cavities and unselected regions', async ({page, request}) => {
  await registerTestMaterials(request)
  const model: Revision = await (await request.post('/api/projects', {data: {name: 'Bulk materials'}})).json()
  await page.goto('/#workspace/' + model.project)
  const circles = [[0, 4], [0, 1], [12, 3], [24, 4]].flatMap(([x, r]) =>
    ['0', 'CIRCLE', '8', 'SECTION', '10', x, '20', 0, '30', 0, '40', r])
  const drawing = ['0', 'SECTION', '2', 'HEADER', '9', '$INSUNITS', '70', '4', '0', 'ENDSEC',
    '0', 'SECTION', '2', 'ENTITIES', ...circles, '0', 'ENDSEC', '0', 'EOF', ''].join('\n')
  await page.locator('input[type=file]').setInputFiles({name: 'three-parts.dxf', mimeType: 'application/dxf', buffer: Buffer.from(drawing)})
  await expect(page.locator('.subtitle')).toContainText('three-parts.dxf')
  const box = page.getByRole('button', {name: 'Box select components'})
  await expect(box).toHaveAttribute('aria-pressed', 'true')
  await page.locator('[data-stage="materials"]').click()
  await expect(box).toHaveAttribute('aria-pressed', 'true')
  await expect(page.getByLabel('Box selection rule')).toHaveValue('crossing')
  await page.getByRole('button', {name: 'Fit and reset view'}).click()
  const current = async (): Promise<Revision> => (await request.get('/api/workspace/' + model.project)).json()
  const before = await current()
  expect(before.setup.faces.filter(f => f.cavity)).toHaveLength(1)
  const a = await screenPoint(page, 2, -0.4), b = await screenPoint(page, 12, 0.4)
  await page.mouse.move(a.x, a.y)
  await page.mouse.down()
  await page.mouse.move(b.x, b.y, {steps: 4})
  await page.mouse.up()
  await expect(page.getByRole('heading', {name: '2 material regions selected'})).toBeVisible()
  const library = page.getByLabel('Assign from the material library')
  await library.selectOption({label: 'QA Dense EPDM'})
  await saveRevision(page)
  const assigned = await current()
  expect(assigned.number).toBe(before.number + 1)
  const pinned = assigned.setup.materials.filter(m => m.name === 'QA Dense EPDM')
  expect(pinned).toHaveLength(1)
  const changed = assigned.setup.faces.filter(f => f.material === pinned[0].id)
  expect(new Set(changed.map(f => f.component)).size).toBe(2)
  expect(assigned.setup.faces.filter(f => f.cavity).every(f => f.material === null)).toBe(true)
  expect(assigned.setup.faces.filter(f => !changed.some(c => c.id === f.id))).toEqual(
    before.setup.faces.filter(f => !changed.some(c => c.id === f.id)))
  await page.getByLabel('Selection mode', { exact: true }).selectOption('face')
  const third = await screenPoint(page, 24, 0)
  await page.keyboard.down('Control')
  await page.mouse.click(third.x, third.y)
  await page.keyboard.up('Control')
  await expect(library).toHaveValue('mixed')
  await expect(page.getByRole('heading', {name: '3 material regions selected'})).toBeVisible()
  await page.reload()
  await expect(page.getByRole('heading', {name: '3 material regions selected'})).toBeVisible()
  expect((await current()).setup.faces).toEqual(assigned.setup.faces)
  await page.getByLabel('Selection mode', {exact: true}).selectOption('face')
  const boxRule = page.getByLabel('Box selection rule')
  await boxRule.selectOption('enclosed')
  async function clipRegions() {
    const from = await screenPoint(page, 2, -0.4), to = await screenPoint(page, 12, 0.4)
    await page.mouse.move(from.x, from.y)
    await page.mouse.down()
    await page.mouse.move(to.x, to.y, {steps: 4})
    await page.mouse.up()
  }
  await clipRegions()
  await expect(library).toHaveCount(0)
  await boxRule.selectOption('crossing')
  await clipRegions()
  await expect(page.getByRole('heading', {name: '2 material regions selected'})).toBeVisible()
  await page.locator('[data-stage="components"]').click()
  await encloseDrawing(page)
  await page.getByRole('button', {name: 'Assign material to selected parts'}).click()
  await expect(page.getByRole('heading', {name: '3 material regions selected'})).toBeVisible()
})

test('a compatible completed mesh dismisses an earlier missing-mesh finding during reassessment', async ({ page, request }) => {
  const model: Revision = await (await request.post('/api/projects', { data: { name: 'Mesh selection test', example: true } })).json()
  await page.goto('/#workspace/' + model.project)
  await page.locator('[data-stage="mesh"]').click()
  await expect(page.getByTestId('next-action')).toContainText('Generate a mesh')
  let release!: () => void
  const gate = new Promise<void>((resolve) => { release = resolve })
  await page.route('**/readiness', async (route) => {
    await gate
    await route.continue().catch(() => {})
  })
  try {
    await meshAndFixture(request, model)
    await page.evaluate(() => window.dispatchEvent(new Event('focus')))
    await expect(page.getByTestId('mesh-status')).toContainText('Mesh ready')
    await expect(page.getByText('Generate a mesh for the current geometry and mesh settings.', { exact: false })).toHaveCount(0)
  } finally { release() }
  await expect(page.locator('[data-stage="mesh"]')).toHaveAttribute('data-state', 'complete')
})
