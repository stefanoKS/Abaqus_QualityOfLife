import { test as base, expect } from '@playwright/test'
import { randomUUID } from 'node:crypto'
import { mkdirSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

/**
 * Measurement and functional tests select English explicitly instead of relying
 * on the (now Japanese) default, so their accessible-label assertions stay
 * stable. The init script runs before application code on every page in the
 * context, including pages opened later in the same test.
 *
 * The API request fixture also gives older result-rendering specs a real saved
 * model binding before they submit a run through `/api/runs`. The saved-model
 * prerequisite itself is exercised through the UI in `files-save-run.spec.ts`
 * and through direct API rejection in the Python suite; every other browser
 * spec only needs a run with a valid sibling destination.
 */
export const test = base.extend({
  context: async ({ context }, use) => {
    await context.addInitScript(() => {
      try {
        window.localStorage.setItem('abaqus-qol.language', 'en')
      } catch {
        // A blocked storage API leaves the Japanese default; individual tests fail loudly.
      }
    })
    await use(context)
  },
  request: async ({ request }, use) => {
    const wrapped = new Proxy(request, {
      get(target, property) {
        if (property !== 'post') {
          const value = Reflect.get(target, property)
          return typeof value === 'function' ? value.bind(target) : value
        }
        return async (url: string, options?: Record<string, unknown>) => {
          const data = (options?.data ?? null) as Record<string, unknown> | null
          if (
            String(url).endsWith('/api/runs') &&
            data &&
            data.revision &&
            data.deck &&
            !data.model_path &&
            !data.document &&
            !data.model_sha
          ) {
            const requested =
              typeof data.output_dir === 'string' && data.output_dir.trim()
                ? data.output_dir
                : join(tmpdir(), 'aqol-auto-bind-' + randomUUID())
            mkdirSync(requested, { recursive: true })
            const saved = await target.post('/api/files/model/save', {
              data: { revision: data.revision, path: join(requested, 'model.aqmodel') },
            })
            if (saved.ok()) {
              const binding = (await saved.json()) as { path: string; sha256: string }
              data.model_path = binding.path
              data.model_sha = binding.sha256
            }
          }
          return target.post(url, options)
        }
      },
    })
    await use(wrapped as typeof request)
  },
})

export { expect }
export type { Page, Locator } from '@playwright/test'
