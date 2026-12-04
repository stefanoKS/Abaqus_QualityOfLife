import { mkdirSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { randomUUID } from 'node:crypto'
import type { Page } from './fixtures'

/** Stub the operating-system selection while exercising the real file save. */
export async function selectSavePath(page: Page, path: string, sha256?: string) {
  await page.route('**/api/files/pick?mode=save&**', (route) =>
    route.fulfill({ json: { path, sha256 } }), { times: 1 })
}

export async function prepareRunSave(page: Page) {
  const folder = join(tmpdir(), 'aqol-browser-submit-' + randomUUID())
  mkdirSync(folder, { recursive: true })
  await selectSavePath(page, join(folder, 'model.aqmodel'))
}

export async function submitRun(page: Page) {
  await prepareRunSave(page)
  await page.getByTestId('submit').click()
}
