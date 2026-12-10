import { expect, test } from './fixtures'
import { currentSetupId, saveRevision } from './save'
import { settleViewport } from './viewport-ready'

test('OTR dimensions preview while typing, keep the camera and persist on commit', async ({ page, request }) => {
  await page.goto('/')
  await page.getByLabel('Simulation type').selectOption('otr_followability')
  await page.getByTestId('file-new').click()
  await expect(page.getByText('3D OTR W/S followability', { exact: true }).first()).toBeVisible()
  const section: (number | string)[] = [0, 'SECTION', 2, 'HEADER', 9, '$INSUNITS', 70, 4,
    0, 'ENDSEC', 0, 'SECTION', 2, 'ENTITIES']
  const corners = [[-2, 0], [2, 0], [2, 2], [-2, 2]]
  corners.forEach(([x, y], i) => {
    const [nextX, nextY] = corners[(i + 1) % corners.length]
    section.push(0, 'LINE', 8, 'SEAL', 10, x, 20, y, 11, nextX, 21, nextY)
  })
  section.push(0, 'ENDSEC', 0, 'EOF')
  await page.locator('input[type=file]').setInputFiles({
    name: 'seal.dxf', mimeType: 'application/dxf', buffer: Buffer.from(section.join('\n') + '\n'),
  })
  await expect(page.locator('.workspace')).toHaveAttribute('data-save-number', '2', { timeout: 60000 })
  await page.locator('[data-stage="mesh"]').click()
  const viewport = page.getByTestId('vtk-viewport')
  const host = viewport.getByRole('application')
  await expect(viewport).toHaveAttribute('data-dimension', '3D')
  await settleViewport(page)
  const defaults = [
    ['Inside wall angle', '110'], ['Wall length', '20'], ['Wall toe offset', '10'],
    ['Base tilt', '10'], ['Floor width', '30'], ['Supported baseline length', '80'],
    ['Baseline bend radius', '30'], ['Baseline tangent angle', '40'],
  ]
  for (const [label, value] of defaults)
    await expect(page.getByRole('spinbutton', { name: new RegExp(label) })).toHaveValue(value)
  for (const view of ['panel', 'baseline', 'seating', 'bond'])
    await expect(page.getByTestId('otr-guide-' + view).getByRole('img')).toHaveAccessibleName(/.+/)
  const initialBounds = (await viewport.getAttribute('data-display-bounds'))!
  const box = (await host.boundingBox())!
  const x = box.x + box.width / 2, y = box.y + box.height / 2
  await page.mouse.move(x, y)
  await page.mouse.down()
  await page.mouse.move(x + 45, y + 21, { steps: 5 })
  await page.mouse.up()
  await page.mouse.move(x, y)
  await page.mouse.down({ button: 'middle' })
  await page.mouse.move(x - 20, y + 16, { steps: 4 })
  await page.mouse.up({ button: 'middle' })
  await viewport.getByRole('button', { name: 'Zoom in' }).click()
  const camera = (await host.getAttribute('data-camera'))!
  const wallLength = page.getByRole('spinbutton', { name: /Wall length/ })
  const beforeEditId = await currentSetupId(page)
  await wallLength.fill('55')
  await expect(viewport).not.toHaveAttribute('data-display-bounds', initialBounds)
  await expect(wallLength).toBeFocused()
  expect(await currentSetupId(page)).toBe(beforeEditId)
  await expect(host).toHaveAttribute('data-camera', camera)
  await wallLength.press('Escape')
  await expect(wallLength).toHaveValue('20')
  await expect(viewport).toHaveAttribute('data-display-bounds', initialBounds)
  await expect(host).toHaveAttribute('data-camera', camera)
  const edits = [
    ['Inside wall angle', '96'], ['Wall length', '18'], ['Wall toe offset', '9'],
    ['Baseline bend radius', '25'], ['Baseline tangent angle', '49'],
    ['Wall starting angle', '30'], ['Initial wall travel distance', '2'],
  ]
  const resample = page.getByRole('checkbox', { name: 'Resample section boundaries' })
  await expect(resample).not.toBeChecked()
  await resample.check()
  await page.getByRole('combobox', { name: 'Wall starting distance', exact: true }).selectOption('manual')
  for (const [label, value] of edits) {
    const input = page.getByRole('spinbutton', { name: new RegExp(label) })
    await input.fill(value)
    await input.press('Tab')
  }
  await saveRevision(page)
  await expect(viewport).not.toHaveAttribute('data-display-bounds', initialBounds)
  await expect(page.getByTestId('otr-guide-baseline')).toContainText('α 49°')
  await expect(page.getByTestId('otr-guide-seating')).toContainText('D 2 mm')
  await expect(page.getByRole('button', { name: 'Update preview' })).toHaveCount(0)
  await expect(host).toHaveAttribute('data-camera', camera)
  const pose = page.getByRole('combobox', { name: 'Wall position in preview', exact: true })
  await expect(pose).toHaveValue('start')
  const seated = page.waitForResponse(resp => resp.url().endsWith('/api/display'))
  await pose.selectOption('seated')
  expect((await seated).ok()).toBe(true)
  await expect(host).toHaveAttribute('data-camera', camera)
  await viewport.getByRole('button', { name: 'Fit and reset view' }).click()
  await expect(host).not.toHaveAttribute('data-camera', camera)
  const setup = (await (await request.get('/api/revisions/' + await currentSetupId(page))).json()).setup
  expect(setup.formulation).toBe('otr_followability')
  expect(setup.mesh.resample).toBe(true)
  expect(setup.extrusion).toMatchObject({ radius: 25, tangent_angle: 49, otr: {
    wall_angle: 96, wall_height: 18, wall_offset: 9, wall_start_angle: 30, wall_start_distance: 2,
  } })
  await page.reload()
  await page.locator('[data-stage="mesh"]').click()
  await expect(resample).toBeChecked()
  for (const [label, value] of edits) {
    await expect(page.getByRole('spinbutton', { name: new RegExp(label) })).toHaveValue(value)
  }
})
