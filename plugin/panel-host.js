import {root,request} from './bridge.js'
import {readFileSync} from 'node:fs'
import {join} from 'node:path'

export function apply(ctx){
  let indexing=false,failed=false
  function embed(cfg){
    if(indexing)return
    indexing=true;failed=false
    request(cfg,{},'embed').catch(()=>{failed=true}).finally(()=>{indexing=false})
  }
  ctx.inject(['webServer'],host=>host.effect(()=>host.webServer.register({
    kind:'exact',path:'/persona-mimic/state',auth:'required',
    async handler(req,res,peer){
      const reply=(status,data)=>{
        res.writeHead(status,{'content-type':'application/json; charset=utf-8','cache-control':'no-store'})
        res.end(JSON.stringify(data))
      }
      try{
        // Current DSH authenticates exact routes before dispatch. Older hosts use requestRejection.
        const legacy=peer==null?ctx.get('connection'):null
        const allowed=peer!=null
          ? peer.principal?.kind==='owner' && !peer.signal?.aborted
          : typeof legacy?.requestRejection==='function' && legacy.requestRejection(req)===undefined
        if(!allowed||
           req.headers['x-mimic-panel']!=='1'||(req.headers.origin&&new URL(req.headers.origin).host!==req.headers.host))
          return reply(403,{error:'请在已登录的 DSH 内打开此页面'})
        const cfg=JSON.parse(readFileSync(join(root,'config.json'),'utf8').replace(/^\uFEFF/,''))
        const op=req.headers['x-mimic-import']
        let input={}
        if(req.method==='POST'){
          if(op==='embed'){embed(cfg);return reply(200,{ok:true})}
          if(op&&!['preview','append'].includes(op))return reply(400,{error:'导入操作无效'})
          if(op==='append'&&indexing)return reply(409,{error:'请等待上次向量索引完成'})
          let bytes=0,parts=[]
          for await(const part of req){
            bytes+=part.length
            if(bytes>(op?16*1024*1024:4096))return reply(413,{error:'文件或请求过大'})
            parts.push(Buffer.from(part))
          }
          if(op){
            const result=await request(cfg,Buffer.concat(parts),op)
            if(op==='append'&&result.total)embed(cfg)
            return reply(result.error?400:200,result)
          }
          input=JSON.parse(Buffer.concat(parts).toString('utf8'))
          if(typeof input?.group!=='string'||(input.person!==null&&typeof input.person!=='string'))
            return reply(400,{error:'选择无效'})
        }else if(req.method!=='GET')return reply(405,{error:'方法不支持'})
        const result=await request(cfg,input,'panel')
        reply(result.error?400:200,{...result,indexing,failed})
      }catch(e){reply(500,{error:e.code==='ENOENT'?'找不到配置或 Python，请检查 config.json 和 python 可执行文件路径':'读取人物数据失败，请检查 Python 路径、config.json 和本地数据库'})}
    }
  }),'mimic routes'),'mimic panel')
}
