"""只读检查本地数据库，不输出用户原文或昵称。"""
import rag
from vectors import encode
c=rag.db()
assert not c.execute('select q,a from samples where test=1 intersect select q,a from samples where test=0').fetchone()
assert not c.execute('select id from samples where test=1 and v is not null').fetchone()
assert not c.execute('select id from samples where test=0 and v is null').fetchone()
assert not c.execute('select id from samples join idx on samples.id=idx.rowid where test=1').fetchone()
for p,q in c.execute('select p,q from samples where test=0 order by length(q) desc limit 3'):
    result=rag.search(c,p,q)
    assert result['mode']=='hybrid' and 0<len(result['examples'])<=3
    assert q in [x for x,y in result['examples']]
    for x,y in result['examples']:
        assert c.execute('select 1 from samples where test=0 and p=? and q=? and a=?',(p,x,y)).fetchone()
v=encode(['服务器又崩了','服务端又挂了','今天吃什么'])
assert v[0]@v[1]>v[0]@v[2]
print('hybrid, isolation and holdout OK')

