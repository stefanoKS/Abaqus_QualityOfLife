import { readFile } from 'node:fs/promises'
import { expect, test } from './fixtures'

test('OTR mesh exports the undeformed 3D weatherstrip', async ({ page, request }) => {
  const path = process.env.SEAL_OTR_EXPORT_MODEL
  test.skip(!path, 'Requires a portable OTR model with a generated mesh')
  const opened = await request.post('/api/files/model/open', { data: { path } })
  expect(opened.ok()).toBeTruthy()
  await page.goto('/#workspace/' + (await opened.json()).id)
  await page.locator('[data-stage="mesh"]').click()
  const link = page.getByRole('link', { name: /Download undeformed 3D/ })
  const pending = page.waitForEvent('download')
  await link.click()
  const file = await pending
  expect(file.suggestedFilename()).toMatch(/-undeformed-surface\.dxf$/)
  expect(await readFile((await file.path())!, 'utf8')).toContain('3DFACE')
})

test('OTR results export both drawings for the displayed frame', async ({ page, request }) => {
  const path = process.env.SEAL_OTR_EXPORT_RESULT
  test.skip(!path, 'Requires a measured portable OTR result')
  const opened = await request.post('/api/files/result/open', { data: { path } })
  expect(opened.ok()).toBeTruthy()
  await page.goto('/#results/' + (await opened.json()).id)
  const panel = page.getByTestId('otr-result')
  for (const [name, suffix, entity] of [
    ['Deformed 3D weatherstrip surface (DXF)', 'surface.dxf', '3DFACE'],
    ['Deformed XY section at Z = 0 (DXF)', 'section-xy.dxf', 'LWPOLYLINE'],
  ]) {
    const button = panel.getByRole('button', { name, exact: true })
    await expect(button).toBeEnabled()
    const frame = await page.getByTestId('playback-status').getAttribute('data-displayed')
    const pending = page.waitForEvent('download')
    await button.click()
    const file = await pending
    expect(file.suggestedFilename()).toContain('-f' + frame + '-' + suffix)
    expect(await readFile((await file.path())!, 'utf8')).toContain(entity)
  }
})
