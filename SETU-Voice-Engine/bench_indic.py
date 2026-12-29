import sys
pad='pad' in sys.argv
from pathlib import Path
import json,hashlib,time
from indic import load,transcribe
from voice import decode
models={}
for root in (Path('benchmark'),Path('benchmark/mixed')):
    rows=[]
    for row in json.loads((root/'cases.json').read_text('utf8')):
        raw=(root/(row['id']+'.wav')).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==row['sha256']
        lang=row['language']
        if lang not in models:models[lang]=load(lang)
        audio=decode(raw)
        start=time.perf_counter()
        segments=transcribe(models[lang],audio,pad)
        row.update(hypothesis=' '.join(s['text'] for s in segments),seconds=round(time.perf_counter()-start,3))
        print(row['id'],row['hypothesis'],flush=True)
        rows.append(json.dumps(row,ensure_ascii=False))
    (root/('indic_pad.jsonl' if pad else 'indic.jsonl')).write_text('\n'.join(rows)+'\n','utf8')
