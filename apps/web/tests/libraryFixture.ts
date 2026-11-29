import type { APIRequestContext } from '@playwright/test'
import type { LibrarySummary, Project } from '../src/api'

/** Fictional materials registered only in the isolated browser-test library. */
export async function registerTestMaterials(request: APIRequestContext) {
  const library: LibrarySummary[] = await (await request.get('/api/materials')).json()
  for (const [name, card] of Object.entries({
    'QA Dense EPDM': { model: 'linear_elastic', density: 1.15e-9, young: 6.2, poisson: 0.44, color: '#dc9b50' },
    'QA Cellular EPDM': { model: 'hyperfoam_test', density: 5.2e-10, color: '#46ad94',
      test_data: [[0, 0, 0], [0.13, 0.1, -0.015], [0.31, 0.25, -0.035], [0.68, 0.5, -0.06], [1.15, 0.75, -0.08]] },
  })) {
    if (library.some((entry) => entry.name === name && !entry.archived)) continue
    const response = await request.post('/api/materials', { data: { name, card } })
    if (!response.ok()) throw new Error(await response.text())
  }
}

export async function pinTestFoam(request: APIRequestContext, setup: Project) {
  const library: LibrarySummary[] = await (await request.get('/api/materials')).json()
  const foam = library.find((item) => item.name === 'QA Cellular EPDM')!
  setup.materials.push({ ...foam.card, id: 'qa_foam', version: 1, name: foam.name,
    test_data: (foam.card.test_data ?? []).map(([a,b,c]) => [a,b,c]), library_id: foam.id, library_version: foam.current_version })
  return 'qa_foam'
}
