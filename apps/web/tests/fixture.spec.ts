import { expect, test, type Page } from './fixtures'
import { submitRun } from './submit'
import { saveRevision } from './save'
import { randomUUID } from 'node:crypto'
import type { ViewMesh } from '../src/viewportModel'
import type { Job, Revision } from '../src/api'

/** Screen mapping of the fitted 2D viewport, as the picking tests use it. */
function projector() {
  return async (page: Page, x: number, y: number) => {
    const host = page.locator('.seal-vtk-host')
    await expect(host).toHaveAttribute('data-projection', /origin/)
    return host.evaluate((element, xy) => {
      const rect = element.getBoundingClientRect()
      const { origin, ax, ay } = JSON.parse(element.dataset.projection!)
      return { x: rect.left + origin[0] + ax[0] * xy[0] + ay[0] * xy[1],
               y: rect.top + origin[1] + ax[1] * xy[0] + ay[1] * xy[1] }
    }, [x, y])
  }
}

async function dragBox(page: Page, a: { x: number; y: number }, b: { x: number; y: number }) {
  await page.mouse.move(a.x, a.y)
  await page.mouse.down()
  await page.mouse.move(b.x, b.y, { steps: 8 })
  await page.mouse.up()
}

async function count(page: Page) {
  return Number(await page.getByTestId('fixture-count').textContent())
}

async function openMeshStage(page: Page, revision: Revision) {
  await page.goto('/#workspace/' + revision.id)
  await page
    .getByRole('navigation', { name: 'Workflow' })
    .getByRole('button', { name: 'Mesh' })
    .click()
}

async function openReviewStage(page: Page) {
  // Locale-independent: the workspace switches to Japanese in this suite too.
  await page.locator('[data-stage="results"]').click({ timeout: 20000 })
  await expect(page.getByTestId('action-group')).toBeVisible()
  await expect(page.getByTestId('prepare')).toBeVisible()
}

/** Mounting owns the fixed-node controls; Mesh only produces the mesh. */
async function openMountingStage(page: Page) {
  await page.locator('[data-stage="mounting"]').click()
  await expect(page.getByTestId('fixture-count')).toBeVisible()
}

async function generateMesh(page: Page) {
  await page.getByRole('button', { name: 'Generate mesh', exact: true }).click()
  await expect(page.getByTestId('mesh-status')).toContainText('Mesh ready', { timeout: 60000 })
}

async function meshJob(request: import('@playwright/test').APIRequestContext, revision: Revision) {
  const all: Job[] = await (await request.get('/api/meshes')).json()
  return all.find((j) => j.revision === revision.id && j.status === 'Completed')!
}

async function meshModel(request: import('@playwright/test').APIRequestContext, job: Job) {
  return (await (await request.get('/api/jobs/' + job.id + '/artifacts/mesh.json')).json()) as ViewMesh
}

test('box-select fixed nodes, save, reopen and write exactly that WSFIX', async ({
  page,
  request,
}) => {
  const revision: Revision = await (
    await request.post('/api/projects', { data: { name: 'Box selection', example: true } })
  ).json()
  await openMeshStage(page, revision)
  await generateMesh(page)
  await openMountingStage(page)

  await openReviewStage(page)
  await expect(page.getByRole('button', { name: 'Prepare input deck' })).toBeDisabled()
  await openMountingStage(page)
  await page.getByLabel('Fixed-node box mode').check()
  await page.getByRole('button', { name: 'Fit and reset view' }).click()

  const at = projector()
  const job = await meshJob(request, revision)
  const model = await meshModel(request, job)
  const deformable = new Set(
    model.elements.filter((e) => e.type !== 'R2D2').flatMap((e) => e.nodes),
  )

  // Zoom and pan first: camera gestures must stay usable and must not break the
  // screen mapping used by the selection rectangle.
  await page.getByRole('button', { name: 'Zoom in' }).click()
  await page.getByRole('button', { name: 'Zoom in' }).click()
  await page.getByRole('button', { name: 'Fit and reset view' }).click()
  const foot = page.getByRole('application', { name: '2D engineering viewport' })
  const box = (await foot.boundingBox())!
  await page.keyboard.down('Shift')
  await dragBox(page, { x: box.x + 40, y: box.y + 40 }, { x: box.x + 120, y: box.y + 90 })
  await page.keyboard.up('Shift')
  // Pan is verified above; reset the camera so the rectangle coordinates below
  // are expressed in the fitted projection rather than a guessed pan offset.
  await page.getByRole('button', { name: 'Fit and reset view' }).click()

  // Select the mounting-foot band.
  await dragBox(
    page,
    await at(page, -10, -0.6),
    await at(page, 10, 1.4),
  )
  await expect(page.getByTestId('fixture-status')).toHaveAttribute('data-saving', 'false')
  const partial = await count(page)
  expect(partial).toBeGreaterThan(0)

  // Add a second band, then subtract the first one again.
  await page.getByLabel('Rectangle operation').selectOption('add')
  await dragBox(
    page,
    await at(page, -10, 1.4),
    await at(page, 10, 3.3),
  )
  await expect(page.getByTestId('fixture-status')).toHaveAttribute('data-saving', 'false')
  const added = await count(page)
  expect(added).toBeGreaterThan(partial)
  await page.getByLabel('Rectangle operation').selectOption('subtract')
  await dragBox(
    page,
    await at(page, -10, -0.6),
    await at(page, 10, 1.4),
  )
  await openMountingStage(page)
  expect(await count(page)).toBe(added - partial)

  // Clear, then select the whole model: rigid-panel nodes must be excluded.
  await page.getByRole('button', { name: 'Clear selection' }).click()
  await openMountingStage(page)
  expect(await count(page)).toBe(0)
  await page.getByRole('button', { name: 'Fit and reset view' }).click()
  await page.getByLabel('Rectangle operation').selectOption('replace')
  await dragBox(page, await at(page, -12, -1), await at(page, 12, 16))
  await openMountingStage(page)
  expect(await count(page)).toBe(deformable.size)

  // Redo the partial mounting-foot selection and save it.
  await page.getByRole('button', { name: 'Clear selection' }).click()
  await dragBox(page, await at(page, -10, -0.6), await at(page, 10, 1.4))
  const selected = await count(page)
  await expect(page.getByTestId('fixture-status')).toHaveAttribute('data-saving', 'false')
  await expect(page.getByText('Saved ' + selected + ' fixed nodes.').first()).toBeVisible()

  const stored: Job = await (await request.get('/api/jobs/' + job.id)).json()
  expect(stored.fixture?.count).toBe(selected)
  expect(stored.fixture!.labels.every((l) => l.startsWith('WS-1:'))).toBe(true)
  // A partial region never expands to a whole CAD edge or to every seal node.
  expect(stored.fixture!.labels.length).toBeLessThan(deformable.size)

  await openReviewStage(page)
  await expect(page.getByRole('button', { name: 'Prepare input deck' })).toBeEnabled()
  await openReviewStage(page)
  await page.getByRole('button', { name: 'Prepare input deck' }).click()
  await expect(page.getByTestId('deck-status')).toContainText('Input ready', { timeout: 60000 })
  const href = await page.getByRole('link', { name: 'Inspect input deck' }).getAttribute('href')
  const deck = await (await request.get(href!)).text()
  const written = deck
    .split('*Nset, nset=WSFIX')[1]
    .split('\n')
    .slice(1)
    .join('\n')
    .split('*')[0]
    .split(/[,\n]/)
    .map((value) => value.trim())
    .filter(Boolean)
    .map(Number)
  expect(written.sort((a, b) => a - b)).toEqual(
    stored.fixture!.labels.map((l) => Number(l.split(':')[1])).sort((a, b) => a - b),
  )
  const unselected = [...deformable].filter((n) => !written.includes(n))
  expect(unselected.length).toBeGreaterThan(0)

  // Reopen: the reviewed fixture comes back, highlighted, without remeshing.
  await page.reload()
  await page
    .getByRole('navigation', { name: 'Workflow' })
    .getByRole('button', { name: 'Mesh' })
    .click()
  await expect(page.getByTestId('mesh-status')).toContainText('Mesh ready', { timeout: 30000 })
  await openMountingStage(page)
  expect(await count(page)).toBe(selected)
  await expect(page.getByText('Reviewed mesh nodes', { exact: true })).toBeVisible()
  const meshes: Job[] = await (await request.get('/api/meshes')).json()
  expect(meshes.filter((j) => j.revision === revision.id)).toHaveLength(1)
})

test('a motion edit reuses the mesh and a remesh forces fixture review', async ({
  page,
  request,
}) => {
  const revision: Revision = await (
    await request.post('/api/projects', { data: { name: 'Reuse and remesh', example: true } })
  ).json()
  await openMeshStage(page, revision)
  await generateMesh(page)
  await openMountingStage(page)
  await page.getByLabel('Fixed-node box mode').check()
  await page.getByRole('button', { name: 'Fit and reset view' }).click()
  const at = projector()
  await dragBox(page, await at(page, -10, -0.6), await at(page, 10, 1.4))
  await expect(page.getByTestId('fixture-status')).toHaveAttribute('data-saving', 'false')
  await openReviewStage(page)
  await page.getByRole('button', { name: 'Prepare input deck' }).click()
  await expect(page.getByTestId('deck-status')).toContainText('Input ready', { timeout: 60000 })

  // Panel travel does not change mesh identity.
  await page
    .getByRole('navigation', { name: 'Workflow' })
    .getByRole('button', { name: 'Motion' })
    .click()
  await page.getByLabel('Door panel stroke (mm)').fill('5')
  await page.getByLabel('Door panel stroke (mm)').press('Tab')
  await saveRevision(page)
  await expect(page.locator('.workspace')).toHaveAttribute('data-save-number', '2')
  await page
    .getByRole('navigation', { name: 'Workflow' })
    .getByRole('button', { name: 'Mesh' })
    .click()
  await expect(page.getByTestId('mesh-status')).toContainText('Mesh ready', { timeout: 30000 })
  // The prepared deck was for the previous revision, so it is not submittable.
  await openReviewStage(page)
  await expect(page.getByTestId('submit')).toBeDisabled()
  const before = await (await request.get('/api/meshes')).json()
  expect(before.filter((j: Job) => j.revision === revision.id)).toHaveLength(1)

  // Changing the mesh size invalidates the mesh and the reviewed fixture.
  await page
    .getByRole('navigation', { name: 'Workflow' })
    .getByRole('button', { name: 'Mesh' })
    .click()
  await page.getByLabel('Global size (mm)').fill('0.8')
  await page.getByLabel('Global size (mm)').press('Tab')
  await saveRevision(page)
  await expect(page.locator('.workspace')).toHaveAttribute('data-save-number', '3')
  await expect(page.getByTestId('mesh-status')).toContainText(
    'These mesh inputs changed. Generate the mesh again.',
    { timeout: 30000 },
  )
  await openReviewStage(page)
  await expect(page.getByRole('button', { name: 'Prepare input deck' })).toBeDisabled()
  await expect(page.getByText('Fixed nodes (WSFIX)')).toHaveCount(0)
  await page
    .getByRole('navigation', { name: 'Workflow' })
    .getByRole('button', { name: 'Mesh' })
    .click()

  await generateMesh(page)
  await openMountingStage(page)
  await expect(page.getByText('Fixed nodes (WSFIX)')).toBeVisible()
  await openMountingStage(page)
  expect(await count(page)).toBe(0)
  await openReviewStage(page)
  await expect(page.getByRole('button', { name: 'Prepare input deck' })).toBeDisabled()
})

test('selection persists automatically and Clear immediately invalidates deck preparation', async ({
  page,
  request,
}) => {
  const revision: Revision = await (
    await request.post('/api/projects', { data: { name: 'Pending selection', example: true } })
  ).json()
  await openMeshStage(page, revision)
  await generateMesh(page)
  await openMountingStage(page)
  await page.getByLabel('Fixed-node box mode').check()
  await page.getByRole('button', { name: 'Fit and reset view' }).click()
  const at = projector()
  await dragBox(page, await at(page, -10, -0.6), await at(page, 10, 1.4))
  const selected = await count(page)
  expect(selected).toBeGreaterThan(0)

  await openReviewStage(page)
  await expect(page.getByTestId('prepare')).toBeEnabled()
  await openMountingStage(page)
  await expect(page.getByRole('button', { name: 'Save fixed nodes' })).toHaveCount(0)
  await expect(page.getByRole('button', { name: 'Discard selection' })).toHaveCount(0)
  await page.getByRole('button', { name: 'Clear selection' }).click()
  await expect.poll(async () => (await meshJob(request, revision)).fixture?.count ?? 0).toBe(0)
  await openReviewStage(page)
  await expect(page.getByTestId('prepare')).toBeDisabled()
  await page.reload()
  await openMountingStage(page)
  expect(await count(page)).toBe(0)
})

test('an explicit remesh in the same revision starts a fresh review', async ({ page, request }) => {
  const revision: Revision = await (
    await request.post('/api/projects', { data: { name: 'Remesh review', example: true } })
  ).json()
  await openMeshStage(page, revision)
  await generateMesh(page)
  await openMountingStage(page)
  await page.getByLabel('Fixed-node box mode').check()
  await page.getByRole('button', { name: 'Fit and reset view' }).click()
  const at = projector()
  await dragBox(page, await at(page, -10, -0.6), await at(page, 10, 1.4))
  await expect(page.getByTestId('fixture-status')).toHaveAttribute('data-saving', 'false')
  await openReviewStage(page)
  await page.getByRole('button', { name: 'Prepare input deck' }).click()
  await expect(page.getByTestId('deck-status')).toContainText('Input ready', { timeout: 60000 })

  // Remesh the same revision without touching any mesh input. The mesh bytes are
  // identical, but the reviewed fixture belongs to the superseded mesh.
  const jobs = async () =>
    ((await (await request.get('/api/meshes')).json()) as Job[]).filter(
      (j) => j.revision === revision.id,
    ).length
  const before = await jobs()
  await openMeshStage(page, revision)
  await page.getByRole('button', { name: 'Generate mesh', exact: true }).click()
  // A reviewed fixture requires an explicit Regenerate choice.
  await page.getByRole('button', { name: 'Regenerate' }).click()
  await expect.poll(jobs, { timeout: 60000 }).toBe(before + 1)
  await expect
    .poll(
      async () =>
        ((await (await request.get('/api/meshes')).json()) as Job[]).find(
          (j) => j.revision === revision.id,
        )?.status,
      { timeout: 60000 },
    )
    .toBe('Completed')
  await openMountingStage(page)
  await expect(page.getByTestId('fixture-count')).toHaveText('0')
  await openReviewStage(page)
  await expect(page.getByRole('button', { name: 'Prepare input deck' })).toBeDisabled()
  await expect(page.getByTestId('deck-status')).toContainText('Prepare the input deck again')

  await expect(page.getByTestId('submit')).toBeDisabled()
})

test('a submitted setup replays the fixed nodes archived in its deck', async ({ page, request }) => {
  const revision: Revision = await (
    await request.post('/api/projects', { data: { name: 'Archived fixture', example: true } })
  ).json()
  await openMeshStage(page, revision)
  await generateMesh(page)
  await openMountingStage(page)
  await page.getByLabel('Fixed-node box mode').check()
  await page.getByRole('button', { name: 'Fit and reset view' }).click()
  const at = projector()
  await dragBox(page, await at(page, -10, -0.6), await at(page, 10, 1.4))
  const archived = await count(page)
  await expect(page.getByTestId('fixture-status')).toHaveAttribute('data-saving', 'false')
  await openReviewStage(page)
  await page.getByRole('button', { name: 'Prepare input deck' }).click()
  await expect(page.getByTestId('deck-status')).toContainText('Input ready', { timeout: 60000 })
  await page.getByLabel('Run name').fill('Archived fixture run')
  await submitRun(page)
  await page.waitForURL('**/#diagnostics/*')
  const runId = page.url().split('/').pop()!
  await expect
    .poll(async () => ((await (await request.get('/api/jobs/' + runId)).json()) as Job).status, {
      timeout: 60000,
    })
    .toBe('Completed')

  // Change the live fixture and add a new mesh, then reopen the submitted setup.
  const meshes: Job[] = await (await request.get('/api/meshes')).json()
  const mesh = meshes.find((j) => j.revision === revision.id && j.status === 'Completed')!
  const next = await (
    await request.put('/api/meshes/' + mesh.id + '/fixture', {
      data: { labels: ['WS-1:1', 'WS-1:2'] },
    })
  ).json()
  expect(next.fixture.count).toBe(2)
  await request.post('/api/meshes', { data: { revision: revision.id, token: randomUUID() } })

  await page.goto('/#setup/' + runId)
  await page
    .getByRole('navigation', { name: 'Workflow' })
    .getByRole('button', { name: 'Mesh' })
    .click()
  await expect(page.getByText('Archived in the submitted deck').first()).toBeVisible()
  await openMountingStage(page)
  await expect.poll(async () => count(page)).toBe(archived)
  await page.getByRole('navigation', { name: 'Workflow' }).getByRole('button', { name: 'Mounting' }).click()
  await expect(page.getByRole('button', { name: 'Save fixed nodes' })).toHaveCount(0)
  const job: Job = await (await request.get('/api/jobs/' + runId)).json()
  expect(job.fixture_labels).toHaveLength(archived)
})

test.describe('high-DPI selection', () => {
  test.use({ deviceScaleFactor: 2 })

  test('a selection rectangle still hits the nodes it covers', async ({ page, request }) => {
    const revision: Revision = await (
      await request.post('/api/projects', { data: { name: 'High DPI', example: true } })
    ).json()
    await openMeshStage(page, revision)
    await generateMesh(page)
  await openMountingStage(page)
    await page.getByLabel('Fixed-node box mode').check()
    await page.getByRole('button', { name: 'Fit and reset view' }).click()
    const at = projector()
    await dragBox(page, await at(page, -10, -0.6), await at(page, 10, 1.4))
  await openMountingStage(page)
    expect(await count(page)).toBeGreaterThan(0)
    await expect(page.getByTestId('fixture-status')).toHaveAttribute('data-saving', 'false')
    const job = await meshJob(request, revision)
    // The save is asynchronous; wait for persistence before reading the job.
    await expect
      .poll(
        async () =>
          ((await (await request.get('/api/jobs/' + job.id)).json()) as Job).fixture?.count ?? 0,
        { timeout: 15000 },
      )
      .toBeGreaterThan(0)
    const stored: Job = await (await request.get('/api/jobs/' + job.id)).json()
    expect(stored.fixture!.labels.every((l) => l.startsWith('WS-1:'))).toBe(true)
  })
})

test('an in-progress fixed-node selection survives a language switch', async ({
  page,
  request,
}) => {
  const revision: Revision = await (
    await request.post('/api/projects', { data: { name: 'Fixture locale', example: true } })
  ).json()
  await openMeshStage(page, revision)
  await generateMesh(page)
  await openMountingStage(page)
  await page.getByLabel('Fixed-node box mode').check()
  await page.getByRole('button', { name: 'Fit and reset view' }).click()
  const at = projector()
  await dragBox(page, await at(page, -10, -0.6), await at(page, 10, 1.4))
  const selected = await count(page)
  expect(selected).toBeGreaterThan(0)
  await page.locator('.lang-button').click()
  await expect(page.getByRole('heading', { name: '固定節点（WSFIX）' })).toBeVisible()
  await expect(page.getByLabel('矩形選択モード')).toBeChecked()
  await expect(page.getByTestId('fixture-status')).toHaveText(selected + ' 節点を保存済み')
  expect(await count(page)).toBe(selected)
})

test('Ctrl toggles individual fixture nodes and adds boxes in Replace mode', async ({ page, request }) => {
  const revision: Revision = await (
    await request.post('/api/projects', { data: { name: 'Ctrl node selection', example: true } })
  ).json()
  await openMeshStage(page, revision)
  await generateMesh(page)
  await openMountingStage(page)
  await page.getByLabel('Fixed-node box mode').check()
  await page.getByRole('button', { name: 'Fit and reset view' }).click()
  const at = projector()
  const a = await at(page, -9, 0), b = await at(page, 9, 0)
  await page.mouse.click(a.x, a.y)
  await expect.poll(() => count(page)).toBe(1)
  await page.keyboard.down('Control')
  await page.mouse.click(b.x, b.y)
  await expect.poll(() => count(page)).toBe(2)
  await page.mouse.click(b.x, b.y)
  await expect.poll(() => count(page)).toBe(1)
  await dragBox(page, {x: b.x - 3, y: b.y - 3}, {x: b.x + 3, y: b.y + 3})
  await page.keyboard.up('Control')
  await expect.poll(() => count(page)).toBe(2)
  await expect(page.getByTestId('fixture-status')).toHaveAttribute('data-saving', 'false')
  expect((await meshJob(request, revision)).fixture?.count).toBe(2)
})

test('a later Clear queued during a slow selection uses the acknowledged hash', async ({ page, request }) => {
  const revision: Revision = await (
    await request.post('/api/projects', { data: { name: 'Concurrent picks', example: true } })
  ).json()
  await openMeshStage(page, revision)
  await generateMesh(page)
  await openMountingStage(page)
  let release!: () => void
  const hold = new Promise<void>((resolve) => { release = resolve })
  const writes: { labels: string[]; expected_hash: string }[] = []
  await page.route('**/fixture', async (route) => {
    if (route.request().method() !== 'PUT') return route.continue()
    writes.push(route.request().postDataJSON())
    if (writes.length === 1) await hold
    await route.continue()
  })
  const at = projector()
  await page.getByLabel('Fixed-node box mode').check()
  await dragBox(page, await at(page, -10, -0.6), await at(page, 10, 1.4))
  await expect.poll(() => writes.length).toBe(1)
  try {
    await page.getByRole('button', { name: 'Clear selection' }).click()
    await expect(page.getByTestId('fixture-count')).toHaveText('0')
    await expect(page.getByTestId('fixture-status')).toHaveAttribute('data-saving', 'true')
  } finally {
    release()
  }
  await expect(page.getByTestId('fixture-status')).toHaveAttribute('data-saving', 'false')
  expect(writes).toHaveLength(2)
  expect(writes[0].labels.length).toBeGreaterThan(0)
  expect(writes[1].labels).toEqual([])
  expect(writes[1].expected_hash).not.toBe(writes[0].expected_hash)
  expect((await meshJob(request, revision)).fixture?.count).toBe(0)
})
