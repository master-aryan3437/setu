"""Locked-model check. Reuse V0.1 generator code with a different random seed in an isolated folder."""
from features import *
import subprocess,joblib,tempfile
from match import stats
with tempfile.TemporaryDirectory(dir=P) as base:
    g=Path(base)/'replica.py'
    src=(OLD/'generate.py').read_text(encoding='utf8')
    assert src.count('random.Random(71026)')==1
    g.write_text(src.replace('random.Random(71026)','random.Random(804102)'),encoding='utf8')
    subprocess.run([sys.executable,str(g)],check=True)
    def read(k):return [json.loads(r) for r in (g.parent/'data'/(k+'.jsonl')).read_text(encoding='utf8').splitlines()]
    rows=list(map(enrich,read('test')))
    truth={r['id']:r for r in read('truth')}
old=json.loads((OLD/'models.json').read_text())
idx=indices(rows)
out={}
for task in ['person','incident']:
    key='person' if task=='person' else 'event'
    truth_ids=np.array([truth[r['id']][key] for r in rows])
    y=truth_ids[idx[0]]==truth_ids[idx[1]]
    model=joblib.load(P/(task+'.joblib'))
    s=predict_bundle(rows,idx,task,model)
    b=baseline.score([baseline.signals(rows[i],rows[j],task) for i,j in zip(*idx)],old[task])>=old[task]['threshold']
    out[task]={'V0.1':stats(y,b),**{k:stats(y,s>=t) for k,t in model['thresholds'].items()}}
    print(task,out[task],flush=True)
save('replica',out)
