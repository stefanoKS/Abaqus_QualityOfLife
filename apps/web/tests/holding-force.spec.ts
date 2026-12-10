import { test, expect, type Page } from './fixtures'
import { currentSetupId, saveRevision } from './save'
import { meshAndDeck } from './pipeline'
import { registerTestMaterials, pinTestFoam } from './libraryFixture'
import type { Revision } from '../src/api'

function drawing() {
  const tags: (string | number)[] = [0, 'SECTION', 2, 'HEADER', 9, '$INSUNITS', 70, 4, 0, 'ENDSEC', 0, 'SECTION', 2, 'ENTITIES']
  for (const [a,b,layer] of [
    [[-5,-5],[5,-5],'WS'], [[5,-5],[5,5],'WS'], [[5,5],[-5,5],'WS'], [[-5,5],[-5,-5],'WS'], [[-7,7],[7,7],'PANEL'],
  ] as [number[],number[],string][]) tags.push(0,'LINE',8,layer,10,a[0],20,a[1],30,0,11,b[0],21,b[1],31,0)
  tags.push(0,'ENDSEC',0,'EOF')
  return Buffer.from(tags.join('\n')+'\n')
}
async function point(page: Page, x: number, y: number) {
  const box = (await page.getByRole('application').boundingBox())!
  const camera = (await page.locator('.seal-vtk-host').getAttribute('data-camera'))!.split(',').map(Number)
  await page.mouse.click(box.x + box.width/2 + (x-camera[3])/(camera[6]*box.width/box.height)*box.width/2,
    box.y + box.height/2 - (y-camera[4])/camera[6]*box.height/2)
}

test('import, draw retaining walls, configure withdrawal, prepare and reopen', async ({page, request}) => {
  await registerTestMaterials(request)
  const created: Revision = await (await request.post('/api/projects', {data:{name:'Holding acceptance',simulation:'holding_force'}})).json()
  await page.goto('/#workspace/'+created.id)
  await page.locator('input[type=file]').setInputFiles({name:'synthetic-holding.dxf',mimeType:'application/dxf',buffer:drawing()})
  await expect(page.locator('.workspace')).toHaveAttribute('data-save-number','2',{timeout:60000})
  let rev: Revision = await (await request.get('/api/revisions/'+await currentSetupId(page))).json()
  expect(rev.setup.analysis.mode).toBe('holding_force')
  const face = rev.setup.faces.find(f=>!f.cavity)!
  for (const c of rev.setup.components) c.role = c.id === face.component ? 'seal' : 'moving_panel'
  face.material = await pinTestFoam(request,rev.setup)
  const vertices = new Map(rev.setup.vertices.map(v=>[v.id,v.xyz]))
  const bottom = rev.setup.edges.find(e=>e.component===face.component && vertices.get(e.start)![1]===-5 && vertices.get(e.end)![1]===-5)!
  rev.setup.selections.find(s=>s.id===rev.setup.mounting.selection)!.entities=[bottom.id]
  rev.setup.motion.angle=-90; rev.setup.motion.stroke=3
  rev.setup.mesh.size=1
  const saved = await request.put('/api/projects/'+rev.project,{data:{base:rev.id,setup:rev.setup}})
  expect(saved.ok(),await saved.text()).toBeTruthy(); rev=await saved.json()
  await page.goto('/#workspace/'+rev.id)
  const workflow=page.getByRole('navigation',{name:'Workflow'})
  await workflow.getByRole('button',{name:/^Components/}).click()
  await expect(page.locator('.seal-vtk-host')).toHaveAttribute('data-camera',/.+/)
  await page.getByRole('button',{name:'Draw two walls',exact:true}).click()
  const prompt = page.getByTestId('holding-wall-prompt')
  await expect(prompt).toContainText('Click 1 of 4')
  await point(page,-6,-5)
  await expect(prompt).toContainText('Click 2 of 4')
  await page.getByRole('button',{name:'Undo last point'}).click()
  await expect(prompt).toContainText('Click 1 of 4')
  await point(page,-6,-5); await point(page,-6,3)
  await expect(prompt).toContainText('Click 3 of 4')
  await point(page,6,-5)
  await expect(prompt).toContainText('Click 4 of 4')
  await point(page,6,3)
  await expect(prompt).toContainText('Both walls are drawn')
  await page.getByRole('button',{name:'Undo last point'}).click()
  await expect(prompt).toContainText('Click 4 of 4')
  await point(page,6,3)
  await expect(page.getByTestId('holding-walls')).toContainText('2 / 2')
  await page.getByRole('button',{name:'Apply retaining walls'}).click()
  await expect.poll(async()=> (await (await request.get('/api/workspace/'+rev.project)).json()).setup.components.length).toBe(4)
  await expect(prompt).toContainText('Both walls are saved')
  const applied = await currentSetupId(page)
  await page.getByRole('button',{name:'Redraw both walls'}).click()
  await point(page,-8,-4)
  await page.getByRole('button',{name:'Cancel changes'}).click()
  await expect(prompt).toContainText('Both walls are saved')
  await expect(page.getByTestId('holding-walls')).toContainText('2 / 2')
  await expect(page.getByRole('button',{name:'Apply retaining walls'})).toBeDisabled()
  expect(await currentSetupId(page)).toBe(applied)
  await page.getByText('Adjust exact coordinates (optional)',{exact:true}).click()
  await expect(page.getByText('For a vertical wall, use the same Start X and End X.',{exact:false})).toBeVisible()
  await page.getByRole('button',{name:'Switch interface to 日本語'}).click()
  await expect(prompt).toContainText('壁2本は保存済みです')
  await page.getByTestId('holding-walls').screenshot({path:process.env.SEAL_WALL_GUIDE_SCREENSHOT || 'test-results/holding-wall-guide.png'})
  await page.getByRole('button',{name:'English に切り替える'}).click()
  await workflow.getByRole('button',{name:/^Motion/}).click()
  await page.getByLabel('Withdrawal stroke',{exact:false}).fill('4')
  await page.getByLabel('Withdrawal stroke',{exact:false}).press('Tab')
  await page.getByLabel('Panel transverse motion').selectOption('guided')
  await saveRevision(page)
  await expect(page.getByTestId('step-plan')).toContainText('Insertion')
  await expect(page.getByTestId('step-plan')).toContainText('Withdrawal')
  rev = await (await request.get('/api/revisions/'+await currentSetupId(page))).json()
  expect(rev.setup.analysis.holding.withdrawal_stroke).toBe(4)
  expect(rev.setup.analysis.holding.transverse).toBe('guided')
  const built=await meshAndDeck(request,rev)
  const inp=await (await request.get('/api/jobs/'+built.deck.id+'/artifacts/analysis.inp')).text()
  expect(inp).toContain('*Step, name=Insertion')
  expect(inp).toContain('*Step, name=Withdrawal')
  expect(inp.split('*Step, name=Withdrawal')[1]).not.toContain('WSFIX')
  await page.reload()
  await workflow.getByRole('button',{name:/^Motion/}).click()
  await expect(page.getByLabel('Withdrawal stroke',{exact:false})).toHaveValue('4')
  await expect(page.getByLabel('Panel transverse motion')).toHaveValue('guided')
  // A wall on the prescribed path is rejected even when loaded from a saved setup.
  const collision = await request.post('/api/projects/'+rev.project+'/holding-walls',
    {data:{base:rev.id,strokes:[[[-6,-5],[-6,5]],[[6,-5],[6,3]]]}})
  expect(collision.ok(),await collision.text()).toBeTruthy()
  const changed: Revision = await collision.json()
  const ready = await (await request.get('/api/revisions/'+changed.id+'/readiness')).json()
  expect(ready.can_prepare).toBe(false)
  expect(ready.findings).toContainEqual(expect.objectContaining({code:'holding.wall_path',severity:'blocker'}))
  await page.goto('/#workspace/'+changed.id)
  await expect(page.getByText(/The panel path touches or crosses a retaining wall/).first()).toBeVisible()
  await page.getByRole('button',{name:'Switch interface to 日本語'}).click()
  await expect(page.getByText(/挿入・引抜き経路が保持壁に接触または交差します/).first()).toBeVisible()
})


test('native holding result opens on withdrawal and preserves the peak across display changes', async ({page, request}) => {
  const path=process.env.SEAL_HOLDING_RESULT
  test.skip(!path,'Requires a locally verified synthetic holding result')
  const response=await request.post('/api/files/result/open',{data:{path}})
  expect(response.ok(),await response.text()).toBeTruthy()
  const run=await response.json()
  await page.goto('/#results/'+run.id)
  const peak=page.getByTestId('holding-peak')
  await expect(peak).toContainText('Peak measured holding force: 1.36772878468 N')
  await expect(page.getByTestId('curve-step')).toHaveValue('withdrawal')
  await page.getByTestId('curve-step').selectOption('insertion')
  await expect(peak).toContainText('1.36772878468 N')
  await page.getByRole('button',{name:'Switch interface to 日本語'}).click()
  await expect(peak).toContainText('最大保持力')
  await page.screenshot({path:process.env.SEAL_HOLDING_SCREENSHOT || 'test-results/holding-result.png'})
})
