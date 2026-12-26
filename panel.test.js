import {test} from 'node:test'
import assert from 'node:assert/strict'
import {apply} from './plugin/panel.js'
import {Readable} from 'node:stream'
import {apply as mount} from './plugin/entry.js'
import {readFileSync} from 'node:fs'

test('面板必须挂载在 DSH 可识别的包根，预设只加载接话逻辑',()=>{
  const patch=readFileSync('plugin/cordis.patch.yml','utf8')
  assert.match(patch,/id: mimic-panel\s+name: '@local\/dsh-persona-mimic'\s+config:\s+role: panel/)
  const calls=[]
  const ctx={inject:([service])=>calls.push(service),on:name=>calls.push(name)}
  mount(ctx,{role:'panel'})
  mount(ctx)
  assert.deepEqual(calls,['webServer','agent/pre-step'])
})

test('注册侧边栏与主面板',async()=>{
  let factory
  globalThis.window={__ModuleLoader__:{load:m=>factory=m.factory}}
  await import('./plugin/client.js')
  const names=[]
  factory(()=>({})).apply({slots:{inject:(_,fn)=>fn(),register:spec=>names.push(spec)}})
  assert.equal(names[0].label,'人物模仿')
  assert.equal(names[1].key,names[0].id)
  delete globalThis.window
})
test('接口拒绝未登录、跨站及未标记请求',async()=>{
  let handler,gate
  const ctx={get:()=>({requestRejection:()=>gate}),inject:(_,fn)=>fn(ctx),effect:fn=>fn(),
    webServer:{register:spec=>handler=spec.handler}}
  apply(ctx)
  async function query(headers,peer){
    let status
    const req=Object.assign(Readable.from([]),{headers,method:'GET'})
    await handler(req,{writeHead:n=>status=n,end:()=>{}},peer)
    return status
  }
  const headers={'x-mimic-panel':'1',host:'localhost'}
  assert.equal(await query({}),403)
  assert.equal(await query({...headers,origin:'https://other.test'}),403)
  gate=401
  assert.equal(await query(headers),403)
  assert.equal(await query(headers,{principal:{kind:'guest'}}),403)
  assert.equal(await query(headers,{principal:{kind:'owner'},signal:{aborted:true}}),403)
  assert.equal(await query(headers,{principal:{kind:'owner'}}),200)
})
