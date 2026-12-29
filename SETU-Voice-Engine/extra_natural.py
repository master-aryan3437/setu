import hashlib,json,time
from pathlib import Path
from indic import load,transcribe
from voice import decode
root=Path('natural/local')
for lang in ['mr','hi']:
 model=load(lang)
 for i in range(1000):
    for p in root.glob(lang+'*.json'):
        out=p.with_suffix('.third')
        if out.exists():continue
        r=json.loads(p.read_text('utf8'))
        raw=(root/r['file']).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==r['sha']
        start=time.perf_counter()
        c=' '.join(s['text'] for s in transcribe(model,decode(raw),pad=False))
        out.write_text(json.dumps(dict(c=c,sha=r['sha'],seconds=time.perf_counter()-start)),'utf8')
    if len(list(root.glob(lang+'*.third')))==10:break
    time.sleep(3)
 else:raise TimeoutError(lang)
 print(lang,'extra passes complete',flush=True)
