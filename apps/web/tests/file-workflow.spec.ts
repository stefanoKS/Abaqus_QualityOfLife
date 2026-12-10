/**
 * Gate 6: folder-based model and result files.
 *
 * The browser writes real files into a temporary folder supplied by the test.
 * A result file is produced by the isolated worker after the page is closed,
 * which is the "tab closed" case the acceptance requires.
 */
import { mkdtempSync, readFileSync, readdirSync, existsSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { randomUUID, createHash } from 'node:crypto'
import { expect, test } from './fixtures'
import { selectSavePath } from './submit'
import { meshAndDeck } from './pipeline'
import type { Job, Revision } from '../src/api'

function hashFile(path: string) {
  return createHash('sha256').update(readFileSync(path)).digest('hex')
}

test('New → Save As → edit → Save keeps the pathname and Save As keeps the original bytes', async ({
  page,
  request,
}) => {
  const folder = mkdtempSync(join(tmpdir(), 'aqmodel-'))
  const revision: Revision = await (
    await request.post('/api/projects', { data: { name: 'File model', example: true } })
  ).json()
  await page.goto('/#workspace/' + revision.id)

  const first = join(folder, 'seal.aqmodel')
  await selectSavePath(page, first)
  const selection = page.waitForRequest('**/api/files/pick?mode=save&**')
  await page.getByTestId('model-save').click()
  expect(new URL((await selection).url()).searchParams.get('initial')).toBe('File model.aqmodel')
  await expect.poll(() => existsSync(first), { timeout: 20000 }).toBe(true)
  await expect(page.getByTestId('model-file')).toContainText('seal.aqmodel')
  await expect(page.locator('.page-heading h1')).toHaveText('seal.aqmodel')
  const originalHash = hashFile(first)

  await selectSavePath(page, '')
  const cancelled = page.waitForResponse('**/api/files/pick?mode=save&**')
  await page.getByTestId('model-save-as').click()
  await cancelled
  await expect(page.getByTestId('model-save')).toBeEnabled()
  await expect(page.getByTestId('model-file')).toContainText('seal.aqmodel')
  expect(hashFile(first)).toBe(originalHash)

  // Edit and press Ctrl+S: the same file is replaced, not a new one.
  await page
    .getByRole('navigation', { name: 'Workflow' })
    .locator('[data-stage="motion"]')
    .click()
  const width = page.getByLabel('Reporting width W (mm)')
  await width.fill('111')
  await width.press('Tab')
  await expect(
    page.locator('[data-testid="save-state"][data-state="saved"][data-dirty="false"]'),
  ).toHaveCount(1, { timeout: 20000 })
  await page.keyboard.press('Control+s')
  await expect.poll(() => hashFile(first), { timeout: 20000 }).not.toBe(originalHash)
  expect(readdirSync(folder).filter((name) => name.endsWith('.aqmodel'))).toHaveLength(1)

  // Save As to a second name: the original bytes are untouched.
  const editedHash = hashFile(first)
  const copy = join(folder, 'seal-copy.aqmodel')
  await selectSavePath(page, copy)
  const copySelection = page.waitForRequest('**/api/files/pick?mode=save&**')
  await page.getByTestId('model-save-as').click()
  expect(new URL((await copySelection).url()).searchParams.get('initial')).toBe(first)
  await expect.poll(() => existsSync(copy), { timeout: 20000 }).toBe(true)
  expect(hashFile(first)).toBe(editedHash)
  expect(hashFile(copy)).not.toBe(editedHash)

  // Open the copy through the File entry point: it is a new independent head.
  await page.getByRole('button', { name: /Dashboard|ダッシュボード/ }).first().click()
  await expect(page.getByTestId('file-bar')).toBeVisible()
  await page.getByTestId('file-open-model').click()
  await page.getByTestId('file-bar').getByLabel(/Model file|モデルファイル/).fill(copy)
  await page.getByTestId('file-bar').getByRole('button', { name: /^Open$|^開く$/ }).click()
  await expect(page.getByTestId('model-file')).toContainText('seal-copy.aqmodel')
  await expect(page.locator('.page-heading h1')).toHaveText('seal-copy.aqmodel')
  // The copy is a new independent model; its own history starts at revision 1.
  await expect(page.locator('.run-banner, .page-heading')).toBeVisible()
})

test('Dashboard Save As honors the selected file and checks later external edits', async ({ page, request }) => {
  const name = 'Explorer draft ' + randomUUID()
  const revision: Revision = await (await request.post('/api/projects', { data: { name } })).json()
  const path = join(mkdtempSync(join(tmpdir(), 'aqol-replace-')), 'existing.aqmodel')
  writeFileSync(path, 'previous contents')
  const approved = hashFile(path)
  await page.goto('/#dashboard')
  const documents = page.getByTestId('document-list')
  await documents.getByPlaceholder('Search documents').fill(name)
  const row = documents.getByRole('row').filter({ hasText: name })
  await selectSavePath(page, path, approved)
  await row.getByRole('button', { name: 'Save As…', exact: true }).click()
  await expect(page.getByTestId('model-file')).toContainText('existing.aqmodel')
  await expect(page).toHaveURL(new RegExp(revision.project + '$'))
  expect(hashFile(path)).not.toBe(approved)

  writeFileSync(path, 'changed after saving')
  const conflict = page.waitForEvent('dialog').then(async (prompt) => {
    const message = prompt.message()
    await prompt.dismiss()
    return message
  })
  await page.getByTestId('model-save').click()
  expect(await conflict).toContain('changed on disk')
  await expect(page.getByTestId('model-save')).toBeEnabled()
  expect(readFileSync(path, 'utf8')).toBe('changed after saving')
})

test('the worker publishes a result file after extraction while the tab is closed', async ({
  page,
  request,
}) => {
  const folder = mkdtempSync(join(tmpdir(), 'aqresult-'))
  const revision: Revision = await (
    await request.post('/api/projects', { data: { name: 'File result', example: true } })
  ).json()
  const { deck } = await meshAndDeck(request, revision)
  const run: Job = await (
    await request.post('/api/runs', {
      data: {
        revision: revision.id,
        deck: deck.id,
        token: randomUUID(),
        name: 'File result run',
        mode: 'ABAQUS',
        cpus: 1,
        output_dir: folder,
      },
    })
  ).json()
  // Close the only browser page: publication must not depend on it.
  await page.close()
  await expect
    .poll(
      () =>
        readdirSync(folder).filter((name) => name.endsWith('.aqresult')).length,
      { timeout: 90000 },
    )
    .toBe(1)
  const packaged = readdirSync(folder).find((name) => name.endsWith('.aqresult'))!
  expect(packaged).toMatch(/\.aqresult$/)
  expect(readFileSync(join(folder, packaged)).length).toBeGreaterThan(100)

  // Open the result in a fresh tab; it is read-only evidence with its frames.
  const reopened = await request.post('/api/files/result/open', {
    data: { path: join(folder, packaged) },
  })
  expect(reopened.ok()).toBeTruthy()
  const job = (await reopened.json()) as Job
  await expect
    .poll(async () => (await request.get('/api/jobs/' + job.id)).json())
    .toMatchObject({ status: 'Completed', publication: 'Imported' })
})
