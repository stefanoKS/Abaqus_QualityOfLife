import { randomUUID } from 'node:crypto'
import { expect, test, type Page } from './fixtures'

async function createProject(
  request: import('@playwright/test').APIRequestContext,
  group: string,
  model: string,
): Promise<{
  group: { id: string; name: string }
  model: { id: string; project: string; setup: { name: string } }
}> {
  const created = await (
    await request.post('/api/groups', { data: { name: group } })
  ).json()
  const revision = await (
    await request.post('/api/projects', {
      data: { name: model, example: true, group: created.id },
    })
  ).json()
  return { group: created, model: revision }
}

async function dashboard(page: Page) {
  await page.goto('/#dashboard')
  if ((await page.locator('html').getAttribute('lang')) !== 'en') {
    await page.locator('.lang-button').click()
  }
  await expect(page.locator('html')).toHaveAttribute('lang', 'en')
}

function legacyRow(page: Page, name: string) {
  return page.getByTestId('document-list').locator('tr').filter({ hasText: name })
}

test('an archived historical model is identified and opens read-only', async ({ page, request }) => {
  const created = await createProject(request, 'Archive project', 'Door A')
  expect(
    (await request.post(`/api/projects/${created.model.project}/archive`)).ok(),
  ).toBeTruthy()
  await dashboard(page)

  // The no-longer-visible project grid is gone, and the archived model is not in
  // the ordinary file-document list.
  await expect(page.locator('.group-card')).toHaveCount(0)
  await expect(legacyRow(page, 'Door A')).toHaveCount(0)

  await page.getByLabel('Show archived').check()
  const row = legacyRow(page, 'Door A')
  await expect(row).toBeVisible()
  await expect(row).toContainText('Archived')
  await row.getByTestId('open-document').click()
  await expect(page).toHaveURL(new RegExp('#workspace/' + created.model.project))
  await expect(page.getByTestId('archived-banner')).toBeVisible()
})

test('restoring a historical model returns it to the default document list', async ({
  page,
  request,
}) => {
  const created = await createProject(request, 'Restore project', 'Door B')
  await request.post(`/api/projects/${created.model.project}/archive`)
  await dashboard(page)
  await expect(legacyRow(page, 'Door B')).toHaveCount(0)

  expect(
    (await request.post(`/api/projects/${created.model.project}/restore`)).ok(),
  ).toBeTruthy()
  // The dashboard polls; a reload is the explicit, deterministic refresh.
  await page.reload()
  await expect(legacyRow(page, 'Door B')).toBeVisible()
  await expect(legacyRow(page, 'Door B')).not.toContainText('Archived')
})
