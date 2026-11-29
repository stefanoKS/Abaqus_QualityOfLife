import { mkdirSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { randomUUID } from 'node:crypto'
import type { Page } from './fixtures'

/**
 * Activate the single Ready/Submit control. An unsaved model opens the
 * "Save model and run…" dialog; choose a unique temporary .aqmodel so the run
 * has a real file to publish beside.
 */
export async function completeSaveDialog(page: Page) {
  const dialog = page.getByTestId('save-as-dialog')
  if (await dialog.isVisible().catch(() => false)) {
    const folder = join(tmpdir(), 'aqol-browser-submit-' + randomUUID())
    mkdirSync(folder, { recursive: true })
    await dialog.getByTestId('save-as-folder').fill(folder)
    await dialog.getByTestId('save-as-name').fill('model')
    await dialog.getByTestId('save-as-confirm').click()
  }
}

export async function submitRun(page: Page) {
  await page.getByTestId('submit').click()
  await completeSaveDialog(page)
}
