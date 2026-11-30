import { expect, test } from './fixtures'
import type { Revision } from '../src/api'

test('Mesh explains an inverted element in either language and clears the warning on retry', async ({
  page, request,
}) => {
  const revision: Revision = await (await request.post('/api/projects', {
    data: { name: 'Mesh recovery', example: true },
  })).json()
  const detail = 'Degenerate or inverted element 435. Adjust element size or repair the boundary.'
  let diagnostic = 'mesh.invalid_element_shape: ' + detail
  await page.route('**/api/meshes?project=*', async (route) => {
    const response = await route.fetch()
    const jobs = await response.json()
    // New (real) retry jobs precede the recorded failure in the API.
    await route.fulfill({ response, json: [...jobs, {
      id: 'old-failure', project: revision.project, revision: revision.id,
      mode: 'MESH', status: 'Failed', diagnostic,
    }] })
  })
  await page.goto('/#workspace/' + revision.id)
  await page.locator('[data-stage="mesh"]').click()
  const warning = page.getByTestId('mesh-failure')
  await expect(warning).toContainText('Global size (mm)')
  await expect(warning).toContainText('element 435')
  await page.locator('.lang-button').click()
  await expect(warning).toContainText('「全体サイズ (mm)」を変更')
  diagnostic = 'mesh.triangle_review_required: algorithm 5 failed.'
  await page.reload()
  await page.locator('[data-stage="mesh"]').click()
  await expect(warning).toContainText('To review a triangle-only mesh')
  await expect(page.getByLabel('Recombine triangles into quads')).toBeChecked()
  await page.locator('.lang-button').click()
  await expect(warning).toContainText('三角形のみのメッシュ')

  // A historical job can have the same diagnostic without the worker's code.
  diagnostic = detail
  await page.reload()
  await page.locator('[data-stage="mesh"]').click()
  await expect(warning).toContainText('try 0.4 mm')
  await page.getByRole('button', { name: 'Generate mesh', exact: true }).click()
  await expect(page.getByTestId('mesh-status')).toContainText('Mesh ready', { timeout: 60000 })
  await expect(warning).toHaveCount(0)
})
