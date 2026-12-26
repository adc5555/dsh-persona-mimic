window.__ModuleLoader__.load({
  id:'@local/dsh-persona-mimic',
  factory(require){
    const {createElement:h,useState,useEffect}=require('react')
    const css=`
    .mm{height:100%;overflow:auto;color:var(--dsw-alias-label-primary);font-size:14px;line-height:1.6}
    .mm main{max-width:940px;margin:auto;padding:30px 28px}
    .mm h2,.mm h3{margin:0 0 6px;font-weight:600}
    .mm small{opacity:.72;font-size:12px}
    .mm input,.mm select,.mm button{border:1px solid #8885;border-radius:9px;background:transparent;color:inherit;padding:8px 12px;font:inherit;min-width:0}
    .mm option{color:CanvasText;background:Canvas}
    .mm button{cursor:pointer}.mm button:hover{background:#8198bf20}.mm button:disabled{opacity:.45;cursor:default}
    .mm .bar{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-bottom:18px}
    .mm .box{border:1px solid #8884;border-radius:14px;padding:18px;min-width:0}
    .mm .cols{display:grid;grid-template-columns:minmax(230px, 42%) 1fr;gap:18px;align-items:start}
    .mm .item{display:flex;justify-content:space-between;align-items:center;text-align:left;gap:8px;width:100%;border-color:transparent;overflow-wrap:anywhere}
    .mm .item small{white-space:nowrap}.mm .item.sel{background:#548aff22;border-color:#548aff65}
    .mm .primary{background:#285cca;color:white;border:none}.mm .primary:hover{background:#234fae}
    .mm .stat{font-size:28px;letter-spacing:-.5px;margin-top:18px}
    .mm .detail{overflow-wrap:anywhere;white-space:pre-wrap;margin:12px 0 24px}
    @media(max-width:780px){.mm .cols{grid-template-columns:1fr}.mm main{padding:16px}}
    `
    function Panel(){
      const [data,set]=useState(null),[group,scope]=useState(''),[person,pick]=useState(''),
        [q,query]=useState(''),[busy,lock]=useState(false),[notice,say]=useState('')
      const [file,choose]=useState(null),[preview,review]=useState(null),[message,report]=useState('')
      async function upload(op,source){
        lock(true);say('');report('')
        try{
          if(op==='preview'){
            choose(null);review(null)
            if(!source||!/[.]csv$/i.test(source.name)||source.size>16*1024*1024)throw Error('请选择不超过 16 MB 的 CSV 文件')
          }
          const res=await fetch(new URL('persona-mimic/state',document.baseURI).pathname,{
            method:'POST',headers:{'x-mimic-panel':'1','x-mimic-import':op,'content-type':'text/csv'},body:source})
          const result=await res.json()
          if(!res.ok||result.error)throw Error(result.error||'读取 CSV 失败')
          if(op==='preview'){choose(source);review(result);return}
          if(op==='append'){
            const first=result.people[0]
            report('已追加 '+result.total+' 条样本，新增 '+result.people.filter(x=>x.new).length+' 位人物。未修改当前模仿对象。')
            if(first){query('');pick(first.name)}
            choose(null);review(null)
          }
          await load()
        }catch(e){report(e.message)}finally{lock(false)}
      }
      async function load(change){
        lock(true);say('')
        try{
          const res=await fetch(new URL('persona-mimic/state',document.baseURI).pathname,{
            method:change?'POST':'GET',cache:'no-store',headers:{'x-mimic-panel':'1','content-type':'application/json'},
            body:change?JSON.stringify(change):undefined})
          const d=await res.json()
          if(!res.ok||d.error)throw Error(d.error||'加载失败')
          set(d)
          if(group&&!d.groups.some(x=>x.id===group))scope('')
          if(change)say('已保存，下一条群消息生效')
        }catch(e){say(e.message)}finally{lock(false)}
      }
      useEffect(()=>{load()},[])
      useEffect(()=>{
        if(!data?.indexing||busy)return
        const timer=setTimeout(()=>load(),4000)
        return ()=>clearTimeout(timer)
      },[data,busy])
      const g=data?.groups.find(x=>x.id===group)
      const active=g?(g.person??g.fallback):data?.default
      const rows=data?.profiles.filter(x=>x.name.toLowerCase().includes(q.trim().toLowerCase()))||[]
      const chosen=rows.find(x=>x.name===(person||active))||rows[0]
      const button=(label,fn,disabled=false,cls='')=>h('button',{disabled:busy||disabled,onClick:fn,className:cls},label)
      return h('div',{className:'mm'},h('style',null,css),h('main',null,
        h('div',{className:'bar'},h('h2',{style:{flex:1}},'人物模仿'),
          h('label',{style:{cursor:'pointer',border:'1px solid #548aff88',borderRadius:9,padding:'8px 14px'}},'＋ 导入 CSV',
            h('input',{hidden:true,type:'file',accept:'.csv,text/csv',disabled:busy||!data,onChange:e=>{
              const f=e.target.files[0];e.target.value='';if(f)upload('preview',f)
            }})),button('刷新',()=>load())),
        h('details',{style:{marginBottom:16}},h('summary',{style:{cursor:'pointer'}},'CSV 格式与导入说明'),
          h('p',null,'UTF-8 或 GB18030，最多 16 MB、15 万行。每次导入一份群聊。文件只交给本机 DSH 处理。'),
          h('pre',null,'时间,发送者,内容\n2025-01-01 10:01:00,小林,今晚几点上线\n2025-01-01 10:01:12,小周,八点吧'),
          h('pre',null,'发送者,上文,回复\n小周,今晚几点上线,八点吧'),
          h('small',null,'单人语料请用第二种格式。群聊按相邻发言配对。同名合并，不同名新建。重复、敏感及无法配对的记录会跳过。')),
        preview&&h('section',{className:'box',style:{marginBottom:18}},
          h('strong',null,file.name+' · '+preview.rows+' 行'),
          h('p',null,preview.total?'可追加 '+preview.total+' 条对话，涉及 '+preview.people.length+' 位人物。同名将合并，请核对后确认。':'没有可追加的对话。请检查重复记录、配对时间或改用上文和回复格式。'),
          h('div',{style:{maxHeight:170,overflowY:'auto'}},preview.people.map(x=>h('div',{key:x.name},(x.new?'新增 · ':'追加 · ')+x.name+'　+'+x.count))),
          h('div',{className:'bar',style:{marginTop:14}},button('确认导入',()=>upload('append',file),!preview.total||data.indexing,'primary'),
            button('取消',()=>{choose(null);review(null)}))),
        message&&h('p',{role:'status'},message),
        data?.indexing?h('p',null,'正在生成本地向量，剩余 '+data.pending+' 条。关键词检索已可用。'):
          data?.pending>0&&h('div',{className:'bar'},'还有 '+data.pending+' 条未生成向量',button('补建向量',()=>upload('embed'))),
        h('div',{className:'bar'},'应用范围',h('select',{style:{maxWidth:'100%'},disabled:busy,value:group,onChange:e=>{scope(e.target.value);pick('');query('');say('')}},
          h('option',{value:''},'默认人物（未单独设置的群）'),
          data?.groups.map(x=>h('option',{key:x.id,value:x.id},'群 · '+x.id.split(':').at(-1))))),
        h('div',{className:'bar box'},h('div',{style:{flex:1,overflowWrap:'anywhere'}},h('small',null,g?.person===null?'当前使用 · 继承设置':'当前使用'),h('h3',null,data?(active||'已关闭'):'—')),
          g&&button('恢复继承',()=>load({group,person:null}),g.person===null),
          button('关闭模仿',()=>load({group,person:''}),!active)),
        h('div',{role:'status',style:{marginBottom:12}},busy?'正在读取…':!data&&notice?'人物库加载失败。'+notice:notice),
        data&&
        h('div',{className:'cols'},h('section',{className:'box'},
          h('div',{className:'bar'},h('strong',null,'人物库'),h('small',null,rows.length+' / '+(data?.profiles.length||0))),
          h('input',{placeholder:'搜索发送者昵称',value:q,style:{width:'100%',boxSizing:'border-box',marginBottom:10},onChange:e=>{query(e.target.value);pick('')}}),
          h('div',{style:{maxHeight:'46vh',overflowY:'auto'}},rows.length?rows.map(x=>h('button',{className:'item '+(chosen===x?'sel':''),key:x.name,onClick:()=>{pick(x.name);say('')}},
            x.name,h('small',null,(active===x.name?'使用中 · ':'')+x.count+' 条'))):'暂无匹配人物')),
          chosen&&h('section',{className:'box'},h('small',null,'本地风格档案'),h('h2',{style:{overflowWrap:'anywhere'}},chosen.name),
            h('div',{className:'stat'},chosen.count.toLocaleString()),h('small',null,'有效对话样本'+(chosen.count<10?' · 样本较少，模仿效果可能不稳定':'')),
            h('p',{className:'detail'},chosen.style),button(active===chosen.name?'正在使用':g?'应用到此群':'设为默认人物',()=>load({group,person:chosen.name}),active===chosen.name,'primary'))),
        h('p',null,h('small',null,'仅在已挂载模仿插件的预设中生效。首次使用请在 QQ 群发送 /preset mimic-chat，再发送 /new。'))))
    }
    function Icon(){return h('svg',{width:17,height:17,viewBox:'0 0 24 24',fill:'none',stroke:'currentColor',strokeWidth:1.7},h('circle',{cx:9,cy:8,r:3.5}),h('path',{d:'M2 20a7 7 0 0 1 14 0M16 5a3.5 3.5 0 0 1 0 7m2 2q4 1 4 6'}))}
    return {inject:['slots'],apply(ctx){ctx.slots.inject('sidebar.panellist',()=>{
      const a=ctx.slots.register({name:'sidebar.panellist',id:'persona-mimic',order:1,label:'人物模仿'},Icon)
      const b=ctx.slots.register({name:'main',key:'persona-mimic'},Panel)
      return ()=>{a?.();b?.()}
    })}}
  }
})
