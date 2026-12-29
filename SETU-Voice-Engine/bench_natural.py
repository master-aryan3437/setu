"""Independent audio decode, cached by checksum for subsequent rule evaluation."""
import json,time,hashlib,sys
from pathlib import Path
from voice import decode
from indic import load,transcribe
from faster_whisper import WhisperModel
from review import params,tokens
root=Path('natural/local')
NEG=set('नाही नाहीत नव्हते नव्हती नसते नहीं नव्हता नका नव्हत्या नसतात नसतो नको नये'.split())
exclude=set('बिना न नाहीच नको मत ना नही नाहीये नसून नसलेले नसल्याने नसलेला नसताना नाहीं avoid not'.split())
def choose(lang):
 rows=[r.split('\t') for r in (root/(lang+'.tsv')).read_text('utf8').splitlines()]
 seen=set();count=[0,0]
 for r in rows:
    if r[0] in seen:continue
    seen.add(r[0])
    terms=set(tokens(r[3]));neg=int(bool(terms&NEG))
    if not neg and terms&exclude:continue
    if count[neg]>=[4,6][neg]:continue
    count[neg]+=1
    yield dict(lang=lang,id=r[0],file=r[1],ref=r[3],target=neg)
 assert count==[4,6],count
whisper=WhisperModel('models/medium',device='cpu',compute_type='int8',cpu_threads=4,local_files_only=True)
for lang in ['mr','hi']:
    while not (root/(lang+'.tsv')).exists():time.sleep(3)
    model=load(lang)
    for row in choose(lang):
        path=root/row['file']
        for i in range(90):
            if path.exists():break
            time.sleep(3)
        raw=path.read_bytes()
        dest=root/(lang+row['id']+'.json')
        digest=hashlib.sha256(raw).hexdigest()
        if dest.exists() and json.loads(dest.read_text('utf8'))['sha']==digest:continue
        audio=decode(raw)
        assert len(audio)<=24*16000
        start=time.perf_counter()
        a=' '.join(s['text'] for s in transcribe(model,audio,pad=True))
        segs,_=whisper.transcribe(audio,language=lang,task='transcribe',vad_filter=True,word_timestamps=True,condition_on_previous_text=False,**params(lang if lang=='mr' else None))
        b=' '.join(s.text.strip() for s in segs).strip()
        row.update(a=a,b=b,sha=digest,seconds=round(time.perf_counter()-start,2))
        dest.write_text(json.dumps(row,ensure_ascii=False),'utf8')
        print(lang,row['id'],row['seconds'],flush=True)
    (root/(lang+'.ids')).write_text(' '.join(r['id'] for r in choose(lang)))
