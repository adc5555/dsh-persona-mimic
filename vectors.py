from pathlib import Path
import re,numpy as np,onnxruntime as ort
import os
base=Path(os.environ.get('DSH_MIMIC_HOME') or Path.home()/'.dsh-persona-mimic')/'model'
vocab={s:i for i,s in enumerate((base/'vocab.txt').read_text(encoding='utf8').splitlines())}
options=ort.SessionOptions()
options.intra_op_num_threads=4
model=ort.InferenceSession(str(base/'model.onnx'),options,providers=['CPUExecutionProvider'])
def tokens(s):
    ids=[101]
    for w in re.findall('[a-z0-9]+|[^\\s]',s.lower()):
        start=0
        while start<len(w):
            end=len(w)
            while end>start:
                piece=('##' if start else '')+w[start:end]
                if piece in vocab:break
                end-=1
            if end==start:
                ids.append(100)
                break
            ids.append(vocab[piece])
            start=end
    return ids[:95]+[102]
def encode(texts):
    batch=list(map(tokens,texts))
    x=np.zeros((len(batch),max(map(len,batch))),dtype=np.int64)
    for i,row in enumerate(batch):x[i,:len(row)]=row
    feed={'input_ids':x,'attention_mask':(x!=0).astype(np.int64),'token_type_ids':np.zeros_like(x)}
    y=model.run(None,{t.name:feed[t.name] for t in model.get_inputs()})[0]
    if y.ndim==3:y=y[:,0]
    return (y/np.linalg.norm(y,axis=1,keepdims=True)).astype('float32')
def index(c):
    rows=c.execute('SELECT id,q FROM samples WHERE test=0 AND v IS NULL ORDER BY length(q)').fetchall()
    for i in range(0,len(rows),48):
        batch=rows[i:i+48]
        vectors=encode([q for _,q in batch])
        c.executemany('UPDATE samples SET v=? WHERE id=?',[(v.tobytes(),j) for (j,_),v in zip(batch,vectors)])
        c.commit()
    print('embedded',len(rows))

