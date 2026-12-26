import {spawn} from 'node:child_process'
import {join} from 'node:path'
import {homedir} from 'node:os'
import {fileURLToPath} from 'node:url'
import {mkdirSync,writeFileSync} from 'node:fs'
const script=fileURLToPath(new URL('../rag.py',import.meta.url))
export const root=process.env.DSH_MIMIC_HOME || join(homedir(),'.dsh-persona-mimic')
mkdirSync(root,{recursive:true})
try{
  writeFileSync(join(root,'config.json'),JSON.stringify({default:'',admins:[],groups:{},cooldownSeconds:18,python:'python'},null,2),{flag:'wx',mode:0o600})
}catch(err){if(err.code!=='EEXIST')throw err}
export function request(cfg,input,op='request'){
  return new Promise((resolve,reject)=>{
    const child=spawn(cfg.python||'python',[script,op],{
      cwd:root,windowsHide:true,timeout:op==='embed'?1800000:Buffer.isBuffer(input)?120000:12000,stdio:['pipe','pipe','ignore']
    })
    let out=''
    child.stdout.setEncoding('utf8').on('data',s=>out+=s)
    child.on('error',reject)
    child.stdin.on('error',reject)
    child.on('close',code=>{try{if(code!==0)throw Error('Python failed');resolve(op==='embed'?{}:JSON.parse(out))}catch(e){reject(e)}})
    child.stdin.end(Buffer.isBuffer(input)?input:JSON.stringify(input))
  })
}
