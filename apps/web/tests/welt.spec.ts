import type { Revision } from '../src/api'
import { registerTestMaterials } from './libraryFixture'
import { currentSetupId, saveRevision } from './save'
import { expect, test } from './fixtures'

test('new Welt model keeps its simulation type and exposes its path inputs', async ({ page }) => {
  await page.goto('/')
  const selector = page.getByRole('combobox', { name: 'Simulation type' })
  await expect(selector).toHaveValue('compression')
  await selector.selectOption('welt_followability')
  await page.getByTestId('file-new').click()
  await expect(page.getByText('3D Welt W/S followability', { exact: true }).first()).toBeVisible()
  await page.locator('[data-stage="mesh"]').click()
  await expect(page.getByText('Bend radius', { exact: false }).first()).toBeVisible()
  await expect(page.locator('[data-stage="motion"]')).toHaveCount(0)
  const revision = await (await page.request.get('/api/revisions/' + (await currentSetupId(page)))).json()
  expect(revision.setup.analysis.template).toBe('static_welt_followability')
  expect(revision.setup.extrusion).toMatchObject({ length: 100, radius: 50, tangent_angle: 40, axial_size: 1 })
  expect(revision.setup.mesh.size).toBe(1)
  const diagram = page.getByTestId('welt-path-diagram')
  const guide = page.getByTestId('welt-plan-guide')
  const angle = page.getByRole('spinbutton', { name: /Final tangent angle/ })
  const radius = page.getByRole('spinbutton', { name: /Bend radius/ })
  const change = async (input: typeof angle, value: string) => { await input.fill(value); await input.press('Tab') }
  await expect(diagram).toBeVisible()
  const initialTip = (await guide.getAttribute('data-tip'))!.split(',').map(Number)
  expect(initialTip[0]).toBeCloseTo(61.040069, 5)
  await change(angle, '90')
  await expect(guide).toHaveAttribute('data-tip', '0,100')
  await expect(diagram).toContainText('Straight guide')
  await change(angle, '140')
  expect(Number((await guide.getAttribute('data-tip'))!.split(',')[0])).toBeCloseTo(-initialTip[0], 5)
  await change(radius, '150')
  await expect(page.getByText(/This bend needs at least/)).toBeVisible()
  await expect(diagram).toHaveCount(0)
})

test('Welt partitions and assigns on XY before sweeping with separate mesh sizes', async ({ page, request }) => {
  await registerTestMaterials(request)
  const model = await (await request.post('/api/projects', { data: { name: 'Split Welt', simulation: 'welt_followability' } })).json()
  await page.goto('/#workspace/' + model.id)
  const pairs: (string | number)[] = [0, 'SECTION', 2, 'HEADER', 9, '$INSUNITS', 70, 4, 0, 'ENDSEC', 0, 'SECTION', 2, 'ENTITIES']
  const ring = [[-3, 0], [3, 0], [3, 2], [-3, 2]]
  for (const [index, [x, y]] of ring.entries()) {
    const [ex, ey] = ring[(index + 1) % ring.length]
    pairs.push(0, 'LINE', 8, 'SEAL', 10, x, 20, y, 11, ex, 21, ey)
  }
  pairs.push(0, 'ENDSEC', 0, 'EOF')
  await page.locator('input[type=file]').setInputFiles({
    name: 'section.dxf', mimeType: 'application/dxf', buffer: Buffer.from(pairs.join('\n') + '\n'),
  })
  await expect(page.locator('.workspace')).toHaveAttribute('data-save-number', '2', { timeout: 60000 })
  const stage = (name: string) => page.locator('[data-stage="' + name + '"]').click()
  await stage('components')
  const viewport = page.getByTestId('vtk-viewport')
  await expect(viewport).toHaveAttribute('data-dimension', '2D')
  await page.locator('.region-list button').first().click()
  await page.getByRole('button', { name: /Precision entry/ }).click()
  for (const [label, value] of [['start X', '-4'], ['end X', '4'], ['start Y', '1'], ['end Y', '1']]) {
    const input = page.getByLabel('Cut ' + label + ' (mm)')
    await input.fill(value)
    await input.press('Tab')
  }
  await page.getByRole('button', { name: 'Add guide from coordinates' }).click()
  await expect(page.getByTestId('partition-plan')).toContainText('2 regions')
  await page.getByRole('button', { name: 'Apply partition' }).click()
  await expect(page.locator('.region-list button')).toHaveCount(2)
  for (const [index, material] of ['QA Dense EPDM', 'QA Cellular EPDM'].entries()) {
    await stage('components')
    await page.locator('.region-list button').nth(index).click()
    await page.getByTestId('assign-material').click()
    await expect(viewport).toHaveAttribute('data-dimension', '2D')
    await page.getByLabel('Assign from the material library').selectOption({ label: material })
    await saveRevision(page)
  }
  await stage('mesh')
  await page.getByRole('button', { name: '2D', exact: true }).click()
  await expect(viewport).toHaveAttribute('data-dimension', '2D')
  const axialControl = page.getByRole('combobox', { name: 'Lengthwise mesh control' })
  await expect(page.getByLabel(/Profile mesh size/)).toHaveValue('1')
  await expect(page.getByLabel(/Lengthwise mesh size/)).toHaveValue('1')
  await axialControl.selectOption('count')
  await expect(page.getByRole('spinbutton', { name: 'Longitudinal subdivisions' })).toBeVisible()
  await axialControl.selectOption('size')
  await page.getByRole('combobox', { name: 'Local edge' }).selectOption({ index: 1 })
  for (const [name, value] of [['Profile mesh size', '0.6'], ['Lengthwise mesh size', '2.8'], ['Edge size (mm)', '0.4']]) {
    const input = page.getByLabel(name, { exact: false })
    await input.fill(value)
    await input.press('Tab')
  }
  await saveRevision(page)
  const head: Revision = await (await request.get('/api/revisions/' + (await currentSetupId(page)))).json()
  expect(head.setup.dimension).toBe('3D')
  expect(head.setup.mesh.size).toBe(0.6)
  expect(Object.values(head.setup.mesh.local)).toContain(0.4)
  expect(head.setup.extrusion.axial_size).toBe(2.8)
  expect(new Set(head.setup.faces.map(f => f.material)).size).toBe(2)
  await page.getByRole('button', { name: 'Generate mesh', exact: true }).click()
  await expect(viewport).toHaveAttribute('data-dimension', '3D')
  await expect(page.getByTestId('mesh-status')).toContainText('Mesh ready', { timeout: 60000 })
})
