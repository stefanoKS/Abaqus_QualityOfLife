/**
 * D: an unsaved model offers "Save model and run…", the result is published
 * beside that exact .aqmodel file, and Dashboard reopens the file read-only.
 *
 * The mesh, fixture and deck are prepared through the real API/worker first so
 * this spec exercises the submit decision and file publication, not meshing.
 */
import { mkdirSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { expect, test, type Page } from './fixtures'
import { selectSavePath } from './submit'
import type { Job, Revision } from '../src/api'
import { meshAndDeck } from './pipeline'
import { saveRevision } from './save'

async function toEnglish(page: Page) {
  if ((await page.locator('html').getAttribute('lang')) !== 'en') {
    await page.locator('.lang-button').click()
  }
  await expect(page.locator('html')).toHaveAttribute('lang', 'en')
}

async function createPrepared(request, name: string): Promise<Revision> {
  const revision: Revision = await (
    await request.post('/api/projects', { data: { name, example: true } })
  ).json()
  await meshAndDeck(request, revision)
  return revision
}

async function openResults(page: Page, revision: Revision) {
  await page.goto('/#workspace/' + revision.id)
  await toEnglish(page)
  await page
    .getByRole('navigation', { name: 'Workflow' })
    .locator('[data-stage="results"]')
    .click()
  await expect(page.getByTestId('action-group')).toBeVisible()
}

test('an unsaved model reads Save model and run… and publishes beside the model', async ({
  page,
  request,
}) => {
  const revision = await createPrepared(request, 'Save and run')
  const folder = join(tmpdir(), `Seal 結果 ${Date.now()}`)
  mkdirSync(folder, { recursive: true })
  await openResults(page, revision)

  // No saved file yet: the action is Save model and run… and the destination is
  // explained, with no editable result-folder input.
  const submit = page.getByRole('button', { name: 'Save model and run…' })
  await expect(submit).toBeEnabled({ timeout: 60000 })
  const pressure = page.getByRole('checkbox', { name: 'Include contact pressure in results' })
  await expect(pressure).toBeChecked()
  await pressure.uncheck()
  await saveRevision(page)
  await expect(submit).toBeDisabled()
  await page.getByRole('button', { name: 'Prepare input deck' }).click()
  await expect(submit).toBeEnabled({ timeout: 60000 })
  const href = await page.getByRole('link', { name: 'Inspect input deck' }).getAttribute('href')
  const deck = await (await request.get(href!)).text()
  expect(deck).not.toMatch(/CSTRESS|CFORCE|\*Contact Output/i)
  expect(deck).toMatch(/\*Contact\b/i)
  expect(deck).toContain('U1, U2, RF1, RF2')
  const output = page.getByTestId('output-dir')
  await expect(output).toHaveAttribute('readonly', '')
  await expect(output).toHaveValue('')
  await selectSavePath(page, join(folder, 'APLR.aqmodel'))
  await submit.click()

  // The successful save resumes the pending submit exactly once.
  await expect(page).toHaveURL(/#diagnostics\//, { timeout: 60000 })
  const runId = decodeURIComponent(page.url().split('#diagnostics/')[1])
  await expect(page.locator('.page-heading .subtitle')).toContainText('APLR.aqmodel')
  await expect
    .poll(
      async () =>
        ((await (await request.get('/api/jobs/' + runId)).json()) as Job).status,
      { timeout: 90000 },
    )
    .toBe('Completed')
  const job: Job = await (await request.get('/api/jobs/' + runId)).json()
  expect(job.publication).toBe('Saved')
  expect(job.output_dir?.toLowerCase()).toBe(folder.toLowerCase())
  expect(job.model_path?.toLowerCase().endsWith('aplr.aqmodel')).toBeTruthy()
  expect(job.result_file).toBeTruthy()
  expect(job.result_file!.toLowerCase().startsWith(folder.toLowerCase())).toBeTruthy()
  expect(job.progress.percent).toBe(100)

  // Dashboard lists both the model and its sibling result file.
  await page.locator('nav').getByRole('button', { name: 'Dashboard' }).click()
  await expect(page.getByTestId('document-list')).toContainText('APLR.aqmodel')
  await expect(page.getByTestId('document-list')).toContainText(/APLR-.*\.aqresult/)

  // The run row opens the portable file read-only, in a fresh job identity.
  const runRow = page.locator(`tr[data-run-id="${runId}"]`)
  await runRow.getByRole('button', { name: 'Open result file' }).click()
  await expect(page).toHaveURL(/#results\//, { timeout: 30000 })
  expect(page.url()).not.toContain(runId)
  await expect(page.locator('.page-heading .subtitle')).toContainText('APLR.aqmodel')
})

test('cancelling Save model and run… queues zero analyses', async ({ page, request }) => {
  const revision = await createPrepared(request, 'Cancel and run')
  const before = (await (await request.get('/api/runs/page?page_size=100')).json()).total
  await openResults(page, revision)
  await selectSavePath(page, '')
  const picked = page.waitForResponse('**/api/files/pick?mode=save&**')
  await page.getByRole('button', { name: 'Save model and run…' }).click()
  await picked
  await expect(page.getByTestId('submit')).toBeEnabled()
  const after = (await (await request.get('/api/runs/page?page_size=100')).json()).total
  expect(after).toBe(before)
  // The editable model remains open.
  await expect(page.getByTestId('vtk-viewport')).toBeVisible()
})
