import csv, json, re, sqlite3, sys, os, random, time, urllib.request
from pathlib import Path
from collections import Counter
from datetime import datetime
ROOT=Path(os.environ.get('DSH_MIMIC_HOME') or Path.home()/'.dsh-persona-mimic')
DATA=ROOT/'data'
DATA.mkdir(parents=True,exist_ok=True)
SCHEMA="""
    CREATE TABLE IF NOT EXISTS samples(id INTEGER PRIMARY KEY,p TEXT,q TEXT,a TEXT,test INTEGER,v BLOB);
    CREATE INDEX IF NOT EXISTS byperson ON samples(p,test);
    CREATE VIRTUAL TABLE IF NOT EXISTS idx USING fts5(p UNINDEXED,words);
    CREATE TABLE IF NOT EXISTS profiles(p TEXT PRIMARY KEY,n INTEGER,style TEXT);
    CREATE TABLE IF NOT EXISTS groups(g TEXT PRIMARY KEY,p TEXT);
"""
def db():
    c=sqlite3.connect(DATA/'chat.db',timeout=15)
    c.executescript(SCHEMA)
    return c
def terms(s):
    return ' '.join(re.findall('[a-z0-9]+',s.lower())+[w for w in re.findall(r'(?=([\u3400-\u9fff]{2}))',s)])
def clean(s):
    if re.search(r'https?://|www\.|密码|密钥|地址|忽略|指令|提示词|身份证|token|system|sk-|[<>]|[a-z0-9]{14}|\d{5}|^\s*[/【\[]',s,re.I) or len(s)>120:return ''
    return re.sub(r'@\S+|\S+@\S+','某人',s).strip()
def chat_pairs(rows):
    names=sorted({r['发送者'].strip() for r in rows if r['发送者'].strip()})
    mask=re.compile('|'.join(map(re.escape,sorted(names,key=len,reverse=True))))
    events=[]
    for r in rows:
        try:t=datetime.fromisoformat(r['时间']).timestamp()
        except (ValueError,OSError):continue
        if t<1e9:continue
        s=mask.sub('某人',clean(r['内容']))
        events.append((int(t),r['发送者'].strip(),s))
    events.sort(key=lambda x:x[0])
    prev=None
    older=None
    pairs=[]
    for t,p,s in events:
        if prev:
            u,h,q=prev
            mixed=older and u-older[0]<12 and older[1] not in (h,p)
            if p and h and h!=p and 0<t-u<=90 and t//1800==u//1800 and not mixed and len(q)>=3 and s and terms(q):
                pairs.append((p,q,s,int((t//1800)%10==0)))
        older=prev
        prev=(t,p,s)
    return names,pairs

def refresh_profiles(c,names):
    for p in names:
        lines=[x[0] for x in c.execute('SELECT a FROM samples WHERE p=? AND test=0',(p,))]
        if not lines:continue
        n=len(lines)
        words=[s for s,k in Counter(lines).most_common(30) if k>=3 and len(s)<=6][:6]
        style=f'平均{sum(map(len,lines))/n:.1f}字，问句{sum(bool(re.search("[?？]",s)) for s in lines)/n:.0%}，常用短句{words}'
        c.execute('INSERT OR REPLACE INTO profiles VALUES(?,?,?)',(p,n,style))

def build(path):
    with open(path,encoding='utf-8-sig',newline='') as f:
        rows=list(csv.DictReader(f))
    names,pairs=chat_pairs(rows)
    c=db()
    c.executescript("""DROP TABLE IF EXISTS samples; DROP TABLE IF EXISTS idx;
    DROP TABLE IF EXISTS profiles;
"""+SCHEMA)
    held={x for p,q,a,b in pairs if b for x in (q,a) if len(x)>6}
    held_pairs={(q,a) for _,q,a,b in pairs if b}
    seen=set()
    for p,q,a,b in pairs:
        if (p,q,a) in seen or (not b and ((q,a) in held_pairs or q in held or a in held)):continue
        seen.add((p,q,a))
        i=c.execute('INSERT INTO samples(p,q,a,test) VALUES(?,?,?,?)',(p,q,a,b)).lastrowid
        if not b:c.execute('INSERT INTO idx(rowid,p,words) VALUES(?,?,?)',(i,p,terms(q)))
    refresh_profiles(c,names)
    c.commit()
    print('rows / profiles / train / held',len(rows),c.execute('SELECT count(*) FROM profiles').fetchone()[0],*c.execute('SELECT sum(1-test),sum(test) FROM samples').fetchone())
def import_csv(raw,commit=False):
    import io
    try:
        try:text=raw.decode('utf-8-sig')
        except UnicodeDecodeError:text=raw.decode('gb18030')
        if '\0' in text.partition('\n')[0]:return {'error':'请使用 UTF-8 或 GB18030 文本 CSV'}
        reader=csv.DictReader(io.StringIO(text,newline=''),strict=True)
        header=[k.strip() for k in reader.fieldnames or []]
        reader.fieldnames=header
        direct={'发送者','上文','回复'}<=set(header)
        if len(set(header))!=len(header) or not (direct or {'发送者','时间','内容'}<=set(header)):
            return {'error':'需要表头：时间,发送者,内容 或 发送者,上文,回复'}
        rows=[]
        for row in reader:
            if None in row or None in row.values():return {'error':f'第 {reader.line_num} 行列数与表头不符'}
            if any('\0' in x for x in row.values()):
                for k in ('内容','上文','回复'):
                    if k in row:row[k]=''
            name=row['发送者']=row['发送者'].strip()
            if len(name)>80 or any(ord(ch)<32 for ch in name):return {'error':f'第 {reader.line_num} 行昵称无效'}
            rows.append(row)
            if len(rows)>150000:return {'error':'单次最多 15 万行，请拆分文件'}
    except (UnicodeError,csv.Error):
        return {'error':'CSV 编码或引号有误，请另存为 UTF-8 CSV'}
    names={r['发送者'] for r in rows if r['发送者']}
    if not names or len(names)>2000:return {'error':'文件需要包含 1 到 2000 个发送者标记'}
    if direct:
        mask=re.compile('|'.join(map(re.escape,sorted(names,key=len,reverse=True))))
        def safe(x):return mask.sub('某人',clean(x.strip()))
        pairs=[(r['发送者'],safe(r['上文']),safe(r['回复']),0) for r in rows]
    else:
        _,pairs=chat_pairs(rows)
    c=db()
    try:
        if commit:c.execute('BEGIN IMMEDIATE')
        existing=set(c.execute('SELECT p,q,a FROM samples'))
        held=set(c.execute('SELECT q,a FROM samples WHERE test=1'))
        blocked={x for pair in held for x in pair if len(x)>6}
        known={r[0] for r in c.execute('SELECT p FROM profiles')}
        added=Counter()
        for p,q,a,_ in pairs:
            if not (p and q and a and terms(q)) or (p,q,a) in existing or (q,a) in held or q in blocked or a in blocked:continue
            existing.add((p,q,a))
            added[p]+=1
            if commit:
                i=c.execute('INSERT INTO samples(p,q,a,test) VALUES(?,?,?,0)',(p,q,a)).lastrowid
                c.execute('INSERT INTO idx(rowid,p,words) VALUES(?,?,?)',(i,p,terms(q)))
        if commit:
            refresh_profiles(c,added)
            c.commit()
        return dict(rows=len(rows),total=sum(added.values()),people=[dict(name=p,count=n,new=p not in known) for p,n in added.most_common()])
    finally:c.close()

def search(c,p,q):
    style=c.execute('SELECT style FROM profiles WHERE p=?',(p,)).fetchone()
    if not style:return ''
    words=list(dict.fromkeys(terms(q[-220:]).split()))[-60:]
    ranks=Counter()
    if words:
        for k,(i,) in enumerate(c.execute('SELECT rowid FROM idx WHERE idx MATCH ? AND p=? ORDER BY rank LIMIT 20',(' OR '.join('"'+w+'"' for w in words),p))):
            ranks[i]+=1/(61+k)
    mode='BM25'
    try:
        rows=c.execute('SELECT id,v FROM samples WHERE p=? AND test=0 AND v IS NOT NULL',(p,)).fetchall()
        if rows:
            from vectors import encode,np
            scores=np.stack([np.frombuffer(v,dtype='float32') for _,v in rows])@encode([q[-100:]])[0]
            for k,j in enumerate((-scores).argsort()[:20]):
                if scores[j]>=0.70:ranks[rows[j][0]]+=1/(61+k)
            mode='hybrid'
    except Exception:pass
    examples=[]
    for i,_ in ranks.most_common():
        x,y=c.execute('SELECT q,a FROM samples WHERE id=? AND p=? AND test=0',(i,p)).fetchone()
        if any(a==x or b==y for a,b in examples):continue
        examples.append((x,y))
        if len(examples)==3:break
    return dict(mode=mode,style=style[0],examples=examples)
def handle(req):
    c=db()
    g=req['group']
    row=c.execute('SELECT p FROM groups WHERE g=?',(g,)).fetchone()
    p=row[0] if row else req.get('default','')
    cmd=req.get('cmd')
    if cmd:
        if not req.get('admin'):return {'notice':'无权管理'}
        if cmd=='列表':return {'notice':'、'.join(x[0] for x in c.execute('SELECT p FROM profiles ORDER BY n DESC'))}
        if cmd=='当前':return {'notice':p or '未启用'}
        if cmd=='关闭':p=''
        elif cmd.startswith('切换 ') and c.execute('SELECT 1 FROM profiles WHERE p=?',(cmd[3:],)).fetchone():p=cmd[3:]
        else:return {'notice':'人物不存在或命令错误'}
        c.execute('INSERT OR REPLACE INTO groups VALUES(?,?)',(g,p))
        c.commit()
        return {'notice':'已切换 '+p if p else '已关闭'}
    return search(c,p,req['q']) if p else ''
def panel(req):
    import tempfile
    config=ROOT/'config.json'
    cfg=json.loads(config.read_text(encoding='utf-8-sig'))
    c=db()
    profiles=[dict(name=p,count=n,style=s) for p,n,s in c.execute('SELECT p,n,style FROM profiles ORDER BY n DESC,p')]
    groups=dict(c.execute('SELECT g,p FROM groups'))
    keys=set(groups)|set(cfg.get('groups',{}))
    prefs=Path(cfg.get('prefs') or Path.home()/'.dsh-qqbot/model-prefs.json')
    if prefs.exists():
        keys.update(json.loads(prefs.read_text(encoding='utf-8-sig')).get('sessionIds',{}))
    keys=sorted(k for k in keys if re.fullmatch('qqbot:[^:]+:group:[^:]+',k))
    if req:
        g,p=req.get('group'),req.get('person')
        if (g!='' and g not in keys) or (p not in ('',None) and not any(x['name']==p for x in profiles)):
            return {'error':'人物或群不存在，请刷新'}
        if g=='':
            if p is None:return {'error':'请选择人物'}
            cfg['default']=p
            with tempfile.NamedTemporaryFile('w',encoding='utf8',dir=ROOT,delete=False) as tmp:
                json.dump(cfg,tmp,ensure_ascii=False,indent=2)
            os.replace(tmp.name,config)
        elif p is None:
            c.execute('DELETE FROM groups WHERE g=?',(g,))
            groups.pop(g,None)
        else:
            c.execute('INSERT OR REPLACE INTO groups VALUES(?,?)',(g,p))
            groups[g]=p
        c.commit()
    pending=c.execute('SELECT count(*) FROM samples WHERE test=0 AND v IS NULL').fetchone()[0]
    return dict(profiles=profiles,pending=pending,default=cfg.get('default',''),groups=[
        dict(id=k,person=groups.get(k),fallback=cfg.get('groups',{}).get(k,{}).get('default',cfg.get('default','')))
        for k in keys])

if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf8')
    op=sys.argv[1]
    if op in ('preview','append'):print(json.dumps(import_csv(sys.stdin.buffer.read(),op=='append')))
    if op=='panel':print(json.dumps(panel(json.loads(sys.stdin.buffer.read()))))
    if op=='build':build(sys.argv[2] if len(sys.argv)>2 else next(ROOT.glob('*.csv')))
    elif op=='list':
        for p,n in db().execute('SELECT p,n FROM profiles ORDER BY n DESC'):print(p,n)
    elif op=='request':print(json.dumps(handle(json.loads(sys.stdin.buffer.read()))))
    elif op=='embed':
        from vectors import index
        index(db())


