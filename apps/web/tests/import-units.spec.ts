import { currentSetupId } from './save'
import { mkdtempSync, readFileSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join, resolve } from 'node:path'
import { expect, test, type Page } from './fixtures'
import type { Revision } from '../src/api'

const MM = resolve('tests/fixtures/units/millimetres.dxf')
const UNITLESS = resolve('tests/fixtures/units/unitless.dxf')
const INCHES = resolve('tests/fixtures/units/inches.dxf')

async function openImport(page: Page, id: string) {
  await page.goto('/#workspace/' + id)
  await page
    .getByRole('navigation', { name: 'Workflow' })
    .getByRole('button', { name: 'Import' })
    .click()
}

test('Import is immediate, records the unit basis and survives failures', async ({
  page,
  request,
}) => {
  const revision: Revision = await (
    await request.post('/api/projects', { data: { name: 'Unit policy' } })
  ).json()
  await openImport(page, revision.id)

  // The checkbox and its confirmation gate are gone; the policy is explained.
  await expect(page.getByTestId('import-unit-policy')).toBeVisible()
  await expect(page.getByLabel('Drawing coordinates are in mm')).toHaveCount(0)
  const button = page
    .locator('.property-body')
    .getByRole('button', { name: 'Import DXF / DWG' })
  await expect(button).toBeEnabled()

  // The first click opens the file picker. Cancelling changes nothing.
  const chooserPromise = page.waitForEvent('filechooser')
  await button.click()
  const chooser = await chooserPromise
  await chooser.setFiles([])
  await page.waitForTimeout(400)
  const revisions = await (
    await request.get('/api/projects/' + revision.project + '/revisions')
  ).json()
  expect(revisions.length).toBe(1)
  await expect(page.getByTestId('no-drawing')).toBeVisible()

  // A unitless drawing imports as project millimetres and says so.
  const unitlessChooser = page.waitForEvent('filechooser')
  await button.click()
  await (await unitlessChooser).setFiles(UNITLESS)
  await expect(page.locator('.subtitle')).toContainText('unitless.dxf', { timeout: 60000 })
  const imported: Revision = await (
    await page.request.get('/api/revisions/' + (await currentSetupId(page)))
  ).json()
  expect(imported.setup.source.unit_basis).toBe('unitless_as_mm')
  await openImport(page, imported.id)
  await expect(page.getByTestId('import-unit-basis')).toContainText(
    'Unitless drawing interpreted as mm.',
  )
  await expect(page.getByTestId('import-unit-basis')).not.toContainText('confirmed')

  // An inches drawing is converted once and recorded; the saved geometry is in mm.
  await page.locator('input[type=file]').setInputFiles(INCHES)
  await expect(page.locator('.subtitle')).toContainText('inches.dxf', { timeout: 60000 })
  const inchesRevision: Revision = await (
    await page.request.get('/api/revisions/' + (await currentSetupId(page)))
  ).json()
  expect(inchesRevision.setup.source.unit_basis).toBe('converted_to_mm')
  expect(inchesRevision.setup.source.unit_factor).toBeCloseTo(25.4)
  expect(inchesRevision.setup.source.unit_declaration).toBe('inches')
  await openImport(page, inchesRevision.id)
  await expect(page.getByTestId('import-unit-basis')).toContainText('converted')
  await expect(page.getByTestId('import-unit-basis')).toContainText('25.4')

  // A corrupt file fails as a job with a readable error; the drawing survives.
  const scratch = mkdtempSync(join(tmpdir(), 'units-browser-'))
  const broken = join(scratch, 'broken.dxf')
  writeFileSync(broken, 'not a dxf')
  await page.locator('input[type=file]').setInputFiles(broken)
  await expect(page.locator('.toast')).toContainText('DXF', { timeout: 60000 })
  await expect(page.locator('.subtitle')).toContainText('inches.dxf')

  // The imported revision is bound to this model only.
  const other: Revision = await (
    await request.post('/api/projects', { data: { name: 'Other model' } })
  ).json()
  await openImport(page, other.id)
  await expect(page.getByTestId('no-drawing')).toBeVisible()
  await openImport(page, inchesRevision.id)
  await expect(page.locator('.subtitle')).toContainText('inches.dxf')
})

test('a crossing import highlights the rejected curves and keeps the saved drawing', async ({ page, request }) => {
  const revision: Revision = await (
    await request.post('/api/projects', { data: { name: 'Crossing preview' } })
  ).json()
  await openImport(page, revision.id)
  await page.locator('input[type=file]').setInputFiles(MM)
  await expect(page.locator('.subtitle')).toContainText('millimetres.dxf', { timeout: 60000 })
  const imported = await currentSetupId(page)
  await openImport(page, imported)

  const dwg = process.env.SEAL_CROSSING_DWG
  if (dwg) {
    await page.locator('input[type=file]').setInputFiles(dwg)
  } else {
    const line = (handle: string, x: number, y: number, endX: number, endY: number) =>
      [0, 'LINE', 5, handle, 8, '0', 10, x, 20, y, 11, endX, 21, endY]
    const crossing = [
      0, 'SECTION', 2, 'ENTITIES',
      ...line('F9', -10, -10, 10, 10),
      ...line('FF', -10, 10, 10, -10),
      0, 'ENDSEC', 0, 'EOF',
    ].join('\n') + '\n'
    await page.locator('input[type=file]').setInputFiles({
      name: 'crossing.dxf',
      mimeType: 'application/dxf',
      buffer: Buffer.from(crossing),
    })
  }

  const canvas = page.getByRole('img', { name: /Curves .* cross or overlap/ })
  await expect(canvas).toBeVisible({ timeout: 60000 })
  if (!dwg) await expect(canvas).toHaveAccessibleName(/F9.*FF|FF.*F9/)
  const focus = page.getByRole('button', { name: 'Problem curves' })
  const full = page.getByRole('button', { name: 'Whole drawing' })
  await expect(focus).toHaveAttribute('aria-pressed', 'true')
  await full.click()
  await expect(full).toHaveAttribute('aria-pressed', 'true')
  const red = await canvas.evaluate((element: HTMLCanvasElement) => {
    const pixels = element.getContext('2d')!.getImageData(0, 0, element.width, element.height).data
    return pixels.some((value, i) => i % 4 === 0 && value === 185 && pixels[i + 1] === 28 && pixels[i + 2] === 28)
  })
  expect(red).toBe(true)
  expect(await currentSetupId(page)).toBe(imported)
  await expect(page.locator('.subtitle')).toContainText('millimetres.dxf')
})

test('a declared-millimetre drawing imports directly', async ({ page, request }) => {
  const revision: Revision = await (
    await request.post('/api/projects', { data: { name: 'MM import' } })
  ).json()
  await openImport(page, revision.id)
  await page.locator('input[type=file]').setInputFiles(MM)
  await expect(page.locator('.subtitle')).toContainText('millimetres.dxf', { timeout: 60000 })
  const imported: Revision = await (
    await page.request.get('/api/revisions/' + (await currentSetupId(page)))
  ).json()
  expect(imported.setup.source.unit_basis).toBe('declared_mm')
  await openImport(page, imported.id)
  await expect(page.getByTestId('import-unit-basis')).toContainText(
    'Drawing declares millimetres; imported directly.',
  )
})

test('off-plane import identifies the CAD curve and explains recovery in both languages', async ({ page, request }) => {
  const revision: Revision = await (
    await request.post('/api/projects', { data: { name: 'Section elevation' } })
  ).json()
  await openImport(page, revision.id)
  const drawing = [
    '0', 'SECTION', '2', 'HEADER', '9', '$ACADVER', '1', 'AC1015',
    '9', '$INSUNITS', '70', '4', '0', 'ENDSEC',
    '0', 'SECTION', '2', 'ENTITIES', '0', 'LINE', '5', 'AB', '8', 'DOOR_PANEL',
    '10', '0', '20', '0', '30', '-0.010001', '11', '5', '21', '0', '31', '0',
    '0', 'ENDSEC', '0', 'EOF', '',
  ].join('\n')
  const submitted = page.waitForResponse(response =>
    response.url().endsWith('/drawing') && response.request().method() === 'POST')
  await page.locator('input[type=file]').setInputFiles({
    name: 'section.dxf', mimeType: 'application/dxf', buffer: Buffer.from(drawing),
  })
  const job = await (await submitted).json()
  const error = page.locator('.property-body [role="alert"]')
  await expect(error).toContainText('On layer “DOOR_PANEL”, LINE AB', { timeout: 60000 })
  await expect(error).toContainText('Z = -0.010001 mm')
  await expect(error).toContainText('within 0.01 mm')
  await page.locator('.lang-button').click()
  await expect(error).toContainText('画層「DOOR_PANEL」の LINE（ハンドル AB）')
  await expect(error).toContainText('ワールド座標の XY 平面（Z = 0）に投影')
  await page.goto('/#diagnostics/' + job.id)
  await expect(page.locator('.property-body .error-text').first()).toContainText('Z = -0.010001 mm')
  await expect(page.locator('.property-body .error-text').first()).toContainText('画層「DOOR_PANEL」')
})


test('native DWG repairs are reported and preserve the original drawing', async ({ page, request }) => {
  const dwg = process.env.SEAL_REPAIR_DWG
  test.skip(!dwg, 'Set SEAL_REPAIR_DWG to the local NONAME_47 drawing')
  const revision: Revision = await (
    await request.post('/api/projects', { data: { name: 'DWG repair verification' } })
  ).json()
  await openImport(page, revision.id)
  await page.locator('input[type=file]').setInputFiles(dwg!)
  const repairs = page.getByTestId('drawing-repairs')
  await expect(repairs).toContainText('Line F9 was shortened by 0.02125 mm to meet curve FF.', { timeout: 60000 })
  await expect(repairs).toContainText('Arc 110 was restored')
  const id = await currentSetupId(page)
  const saved: Revision = await (await request.get('/api/revisions/' + id)).json()
  expect(saved.setup.faces.filter((face) => !face.cavity)).toHaveLength(1)
  expect(saved.setup.faces.filter((face) => face.cavity)).toHaveLength(2)
  expect(saved.setup.components).toHaveLength(1)
  expect(saved.setup.source.repairs.map((repair) => repair.handle)).toEqual(['F9', '110'])
  const source = await request.get('/api/revisions/' + id + '/drawing')
  expect(source.ok()).toBe(true)
  expect((await source.body()).equals(readFileSync(dwg!))).toBe(true)
  await openImport(page, id)
  await expect(page.getByTestId('drawing-repairs')).toContainText('Arc 110 was restored')
})
