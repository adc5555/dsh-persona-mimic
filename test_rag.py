import tempfile,os
_test_home=tempfile.TemporaryDirectory()
os.environ["DSH_MIMIC_HOME"]=_test_home.name
import rag
from pathlib import Path
with tempfile.TemporaryDirectory() as tmp:
    rag.DATA=Path(tmp)
    f=rag.DATA/'sample.csv'
    f.write_text('时间,发送方,发送者,内容\n2025-01-01 10:32:00,群,甲,服务器崩了\n2025-01-01 10:32:10,群,乙,看看后台\n2025-01-01 10:35:00,群,丙,服务器掉线了\n2025-01-01 10:35:10,群,丁,重启一下\n',encoding='utf8')
    rag.build(f)
    def send(g='A',cmd='',admin=True):return rag.handle(dict(group=g,cmd=cmd,admin=admin,q='服务器',default='丁'))
    assert send(cmd='切换 乙',admin=False)['notice']=='无权管理'
    assert send(cmd='切换 乙')['notice']=='已切换 乙'
    assert send()['examples']==[('服务器崩了','看看后台')]
    assert send('B')['examples']==[('服务器掉线了','重启一下')]
    assert send()['mode']=='BM25'
    assert rag.search(rag.db(),'乙','今天吃饭')['examples']==[]
    assert send(cmd='关闭') and send()==''
    assert not rag.clean('密码123456')
    rag.ROOT=rag.DATA
    import json
    key='qqbot:1:group:A'
    cfg=rag.ROOT/'config.json'
    cfg.write_text(json.dumps({'default':'丁','admins':['a'],'groups':{key:{}},'prefs':str(rag.DATA/'empty.json')}))
    assert len(rag.panel({})['profiles'])==2
    assert rag.panel({'group':'','person':'乙'})['default']=='乙'
    assert json.loads(cfg.read_text(encoding='utf8'))['admins']==['a']
    assert rag.panel({'group':key,'person':'丁'})['groups'][0]['person']=='丁'
    assert send(key)['examples']==[('服务器掉线了','重启一下')]
    assert rag.panel({'group':key,'person':''})['groups'][0]['person']==''
    assert not send(key)
    assert rag.panel({'group':key,'person':None})['groups'][0]['person'] is None
    assert 'error' in rag.panel({'group':'unknown','person':'乙'})
    assert 'error' in rag.panel({'group':key,'person':'丙'})
    assert rag.import_csv(f.read_bytes())['total']==0
    assert 'error' in rag.import_csv(b'wrong,header\nx,y',True)
    raw='发送者,上文,回复\n小周,今晚几点上线,八点吧\n乙,今天吃什么,面条\n小周,今晚几点上线,八点吧'.encode('gb18030')
    assert rag.import_csv(raw)['total']==2
    assert send(cmd='切换 小周')['notice']=='人物不存在或命令错误'
    result=rag.import_csv(raw,True)
    assert result['total']==2 and sum(x['new'] for x in result['people'])==1
    assert rag.import_csv(raw,True)['total']==0
    assert send()==''
    assert send(cmd='切换 小周')['notice']=='已切换 小周'
    assert rag.handle(dict(group='A',q='今晚几点'))['examples']==[('今晚几点上线','八点吧')]
    assert rag.db().execute("SELECT n FROM profiles WHERE p='乙'").fetchone()[0]==2
    import gc; gc.collect()
print('offline tests passed')


