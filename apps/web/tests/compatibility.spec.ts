import { expect, test } from './fixtures'

/**
 * A tab and the API must agree on the browser release and API generation. An
 * incompatible pair shows one recovery action and cannot create a project.
 */
test('a stale tab is explained and project creation is disabled until reload', async ({
  page,
}) => {
  await page.route('**/api/health', (route) =>
    route.fulfill({
      json: {
        product: 'Abaqus QOL',
        status: 'ready',
        api: 3,
        release: 'ffffffffffff',
        frontend: 'index-OTHER.js',
      },
    }),
  )
  await page.goto('/#dashboard')
  const banner = page.getByTestId('compat-banner')
  await expect(banner).toBeVisible()
  await expect(banner).toContainText('different browser build')
  await expect(page.getByTestId('file-new')).toBeDisabled()

  // The recovery action is a reload; clearing the mismatch restores writes.
  await page.unroute('**/api/health')
  await page.reload()
  await expect(page.getByTestId('compat-banner')).toHaveCount(0)
  await expect(page.getByTestId('file-new')).toBeEnabled()
})

test('an API generation mismatch offers restart, not a misleading reload', async ({ page }) => {
  await page.route('**/api/health', (route) =>
    route.fulfill({
      json: {
        product: 'Abaqus QOL',
        status: 'ready',
        api: 2,
        release: 'legacy',
        frontend: 'index-OTHER.js',
      },
    }),
  )
  await page.goto('/#dashboard')
  const banner = page.getByTestId('compat-banner')
  await expect(banner).toBeVisible()
  await expect(banner).toContainText('different generations')
  await expect(banner.getByRole('button', { name: 'Reload' })).toHaveCount(0)
  await expect(page.getByTestId('file-new')).toBeDisabled()

  // The API refuses a write from an identified stale tab even if a UI is bypassed.
  const refused = await page.request.post('/api/projects', {
    data: { name: 'Bypass', example: false },
    headers: { 'X-Abaqus-QOL-Client': 'index-OTHER.js', 'X-Abaqus-QOL-Api': '3' },
  })
  expect(refused.status()).toBe(409)
})

test('a mismatched client cannot prepare or submit from Review', async ({ page, request }) => {
  const revision = await (await request.post('/api/projects', {
    data: { name: 'Incompatible review', example: true },
  })).json()
  await page.route('**/api/health', (route) => route.fulfill({
    json: { product: 'Abaqus QOL', status: 'ready', api: 2, release: 'legacy', frontend: 'index-OTHER.js' },
  }))
  await page.goto('/#workspace/' + revision.id)
  await page.locator('[data-stage="results"]').click()
  const actions = page.getByTestId('action-group')
  await expect(actions.getByRole('button', { name: 'Prepare input deck' })).toBeDisabled()
  await expect(actions.getByRole('button', { name: 'Save model and run…' })).toBeDisabled()
  await expect(actions).toContainText('disabled')
})

test('a lost new-model response is reported without opening a workspace', async ({ page }) => {
  let dropped = false
  await page.route('**/api/projects', async (route) => {
    if (dropped) {
      await route.continue()
      return
    }
    dropped = true
    // Commit the creation on the server, then lose the response.
    await route.fetch()
    await route.abort('failed')
  })
  await page.goto('/#dashboard')
  await page.getByTestId('file-new').click()
  await expect(page.locator('.toast')).toBeVisible()
  await expect(page).toHaveURL(/#dashboard/)
})
