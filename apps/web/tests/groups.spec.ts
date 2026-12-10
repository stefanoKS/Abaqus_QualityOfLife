import { registerTestMaterials } from './libraryFixture'
import { expect, test } from './fixtures'

test.beforeAll(async ({ request }) => { await registerTestMaterials(request) })

test('historical project groups stay reachable as legacy documents without a Projects grid', async ({
  page,
  request,
}) => {
  const unique = '5q45 · ' + test.info().title
  const group = await (await request.post('/api/groups', { data: { name: unique } })).json()
  const model = await (
    await request.post('/api/projects', {
      data: { name: 'Door 3D variant', dimension: '3D', group: group.id },
    })
  ).json()

  await page.goto('/#dashboard')
  // The default workflow no longer renders a project card or a project filter.
  await expect(page.locator('.group-card')).toHaveCount(0)
  await expect(page.getByRole('button', { name: 'New project' })).toHaveCount(0)
  await expect(page.getByLabel('Filter by project')).toHaveCount(0)

  // The historical model is still reachable through the draft/legacy entry.
  const documents = page.getByTestId('document-list')
  const row = documents.locator('tr').filter({ hasText: 'Door 3D variant' })
  await expect(row).toHaveAttribute('data-document-source', 'legacy')
  await expect(row).toContainText('Historical model')
  await row.getByTestId('open-document').click()
  await expect(page).toHaveURL(new RegExp('#workspace/' + model.project))
  await expect(page.locator('.subtitle')).toContainText('3D')
})

test('an in-progress region selection survives a language switch', async ({ page, request }) => {
  const revision = await (
    await request.post('/api/projects', { data: { name: 'Selection locale', example: true } })
  ).json()
  await page.goto('/#workspace/' + revision.id)
  await page.getByRole('button', { name: 'Expand Weatherstrip' }).click()
  await page
    .locator('.tree')
    .getByRole('button', { name: 'Hollow bulb', exact: true })
    .click()
  await expect(page.getByRole('heading', { name: 'Hollow bulb' })).toBeVisible()
  await page.getByTestId('assign-material').click()
  await page.getByLabel('Assign from the material library').selectOption({ label: 'QA Dense EPDM' })
  await page.locator('.lang-button').click()

  // Same selected region and the same edit, now in Japanese. The automatic
  // writer may still be committing, but it never remounts this form: the chosen
  // card and the region selection survive the language switch.
  await expect(page.getByRole('heading', { name: 'Hollow bulb' })).toBeVisible()
  await expect(page.getByLabel('材料ライブラリから割当').locator('option:checked')).toHaveText('QA Dense EPDM')
  await expect(page.getByTestId('save-state')).toHaveAttribute('data-state', 'saved', {
    timeout: 15000,
  })
  await expect(page.locator('.statusbar')).toContainText('自動保存済み')
})
