import { test, expect, type APIRequestContext } from './fixtures'
import { currentSetupId, saveRevision } from './save'
import { registerTestMaterials } from './libraryFixture'
import type { Revision } from '../src/api'

// Adjacent sponge/rubber partitions, an enclosed metal insert and a real void.
// The same CAD topology exercises plane-stress and both swept-solid workflows.
function drawing(panel: boolean) {
  const tags: (string | number)[] = [0,'SECTION',2,'HEADER',9,'$INSUNITS',70,4,0,'ENDSEC',0,'SECTION',2,'ENTITIES']
  const seen = new Set<string>()
  const rings = [[[-3,0],[3,0],[3,3],[-3,3]], [[-3,3],[3,3],[3,4],[-3,4]],
    [[-2,1],[0,1],[0,2],[-2,2]], [[1,1],[2,1],[2,2],[1,2]]]
  const line = (a: number[], b: number[], layer: string) => tags.push(0,'LINE',8,layer,10,a[0],20,a[1],30,0,11,b[0],21,b[1],31,0)
  for (const ring of rings) for (let i=0;i<ring.length;i++) {
    const a=ring[i], b=ring[(i+1)%ring.length], key=[a.join(','),b.join(',')].sort().join(';')
    if (!seen.has(key)) { seen.add(key); line(a,b,'SEAL') }
  }
  if(panel) line([-4,5],[4,5],'PANEL')
  tags.push(0,'ENDSEC',0,'EOF')
  return Buffer.from(tags.join('\n')+'\n')
}

async function meshJob(request: APIRequestContext, revision: string) {
  const response = await request.post('/api/meshes',{data:{revision,token:crypto.randomUUID()}})
  expect(response.ok(),await response.text()).toBeTruthy()
  const job=await response.json()
  await expect.poll(async()=> (await (await request.get('/api/jobs/'+job.id)).json()).status,{timeout:60000}).toBe('Completed')
  return {id:job.id, mesh:await (await request.get('/api/jobs/'+job.id+'/artifacts/mesh.json')).json()}
}

for (const simulation of ['compression','welt_followability','otr_followability'] as const) {
  test(simulation+': separate sponge, rubber and enclosed metal survive mesh, deck and reopen', async ({page,request}) => {
    await registerTestMaterials(request)
    const metal=await request.post('/api/materials',{data:{name:'QA Insert '+simulation,card:{model:'linear_elastic',young:206000,poisson:0.3,density:7.65e-9,color:'#999999'}}})
    expect(metal.ok(),await metal.text()).toBeTruthy()
    const metalCard=await metal.json()
    let rev: Revision = await (await request.post('/api/projects',{data:{name:'Multipartition '+simulation,simulation}})).json()
    await page.goto('/#workspace/'+rev.id)
    await page.locator('input[type=file]').setInputFiles({name:'multimaterial.dxf',mimeType:'application/dxf',buffer:drawing(simulation==='compression')})
    await expect(page.locator('.workspace')).toHaveAttribute('data-save-number','2',{timeout:60000})
    rev=await (await request.get('/api/revisions/'+await currentSetupId(page))).json()
    expect(rev.setup.faces).toHaveLength(4)
    const vertices=new Map(rev.setup.vertices.map(v=>[v.id,v.xyz]))
    const edges=new Map(rev.setup.edges.map(e=>[e.id,e]))
    const points=(f:typeof rev.setup.faces[number])=>f.loops[0].map(id=>vertices.get(edges.get(id.replace(/^-/,''))!.start)!)
    const sponge=rev.setup.faces.find(f=>!f.cavity && points(f).some(p=>p[1]===4))!
    const rubber=rev.setup.faces.find(f=>!f.cavity && f.id!==sponge.id)!
    const insert=rev.setup.faces.find(f=>f.cavity && points(f).some(p=>p[0]<0))!
    const voidFace=rev.setup.faces.find(f=>f.cavity && f.id!==insert.id)!
    for(const component of rev.setup.components) component.role=component.id===rubber.component?'seal':'moving_panel'
    rev.setup.mesh.size=0.6
    if(simulation==='compression') {
      rev.setup.motion.angle=-90; rev.setup.motion.stroke=1.5
      const base=rev.setup.edges.find(e=>e.component===rubber.component && vertices.get(e.start)![1]===0 && vertices.get(e.end)![1]===0)!
      rev.setup.selections.find(s=>s.id===rev.setup.mounting.selection)!.entities=[base.id]
    } else {
      Object.assign(rev.setup.extrusion,{length:15,radius:8,tangent_angle:60,axial_size:2})
      if(rev.setup.extrusion.otr) Object.assign(rev.setup.extrusion.otr,{guide_length:12,wall_offset:12,wall_height:15,floor_width:30})
    }
    const saved=await request.put('/api/projects/'+rev.project,{data:{base:rev.id,setup:rev.setup}})
    expect(saved.ok(),await saved.text()).toBeTruthy(); rev=await saved.json()
    await page.goto('/#workspace/'+rev.id)
    await page.locator('[data-stage="materials"]').click()
    await expect(page.getByTestId('vtk-viewport')).toHaveAttribute('data-dimension','2D')
    const picker=page.getByTestId('material-region-picker')
    await expect(picker.locator('option')).toHaveCount(5)
    for(const [id,name] of [[sponge.id,'QA Cellular EPDM'],[rubber.id,'QA Dense EPDM'],[insert.id,metalCard.name]]) {
      await picker.selectOption(id)
      await expect(page.getByLabel('Selection mode')).toHaveValue('face')
      await page.getByLabel('Assign from the material library').selectOption({label:name})
    }
    await saveRevision(page)
    rev=await (await request.get('/api/revisions/'+await currentSetupId(page))).json()
    expect(rev.setup.faces.find(f=>f.id===voidFace.id)!.material).toBeNull()
    for(const [id,name] of [[sponge.id,'QA Cellular EPDM'],[rubber.id,'QA Dense EPDM'],[insert.id,metalCard.name]]) {
      const assigned=rev.setup.faces.find(f=>f.id===id)!.material
      expect(rev.setup.materials.find(m=>m.id===assigned)!.name).toBe(name)
    }
    const built=await meshJob(request,rev.id)
    const elements=built.mesh.elements as {entity:string,nodes:number[],type:string}[]
    const nodes=(id:string)=>new Set(elements.filter(e=>e.entity===id).flatMap(e=>e.nodes))
    const solidNodes=nodes(rubber.id)
    for(const f of [sponge,insert]) {
      const common=[...nodes(f.id)].filter(n=>solidNodes.has(n))
      expect(common.length).toBeGreaterThan(1)
      if(simulation!=='compression') {
        const coords=new Map<number,number[]>(built.mesh.nodes.map((n:{id:number,xyz:number[]})=>[n.id,n.xyz]))
        expect(new Set(common.map(n=>coords.get(n)![2])).size).toBe((built.mesh.welt ?? built.mesh.otr).stations.length)
        expect(elements.filter(e=>e.entity===f.id).every(e=>e.type.startsWith('C3D'))).toBeTruthy()
      }
    }
    expect(nodes(voidFace.id).size).toBe(0)
    if(simulation==='compression') {
      const labels=(await (await request.post('/api/meshes/'+built.id+'/fixture/edges',{data:{}})).json()).labels
      expect((await request.put('/api/meshes/'+built.id+'/fixture',{data:{labels}})).ok()).toBeTruthy()
    }
    const response=await request.post('/api/decks',{data:{revision:rev.id,mesh:built.id,token:crypto.randomUUID()}})
    expect(response.ok(),await response.text()).toBeTruthy()
    const deck=await response.json()
    await expect.poll(async()=> (await (await request.get('/api/jobs/'+deck.id)).json()).status,{timeout:60000}).toBe('Completed')
    const inp=await (await request.get('/api/jobs/'+deck.id+'/artifacts/analysis.inp')).text()
    expect(inp.match(/\*Solid Section/gi)).toHaveLength(3)
    expect(inp).toContain('206000')
    await page.reload()
    await page.locator('[data-stage="materials"]').click()
    await picker.selectOption(insert.id)
    await expect(page.getByLabel('Assign from the material library')).toHaveValue(metalCard.id)
    // Clearing an insert must change the mesh identity and restore a void.
    await page.getByLabel('Assign from the material library').selectOption('')
    await saveRevision(page)
    const cleared: Revision=await (await request.get('/api/revisions/'+await currentSetupId(page))).json()
    expect(cleared.mesh_compat).not.toBe(rev.mesh_compat)
    const hollow=await meshJob(request,cleared.id)
    expect(hollow.mesh.elements.some((e:{entity:string})=>e.entity===insert.id)).toBe(false)
    expect(hollow.mesh.elements.some((e:{entity:string})=>e.entity===voidFace.id)).toBe(false)
  })
}
