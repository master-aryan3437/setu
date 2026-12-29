from pathlib import Path
import wave,json,hashlib
root=Path('benchmark');dest=root/'mixed';dest.mkdir(exist_ok=True)
rows=[]
def pcm(p):
 with wave.open(str(p),'rb') as w:
    assert (w.getnchannels(),w.getsampwidth(),w.getframerate())==(1,2,22050)
    return w.readframes(w.getnframes())
for row in json.loads((root/'cases.json').read_text('utf8')):
 if row['id'][2] not in '01': continue
 path=dest/(row['id']+'.wav')
 with wave.open(str(path),'wb') as w:
    w.setparams((1,2,22050,0,'NONE','NONE'))
    w.writeframes(pcm(dest/'prefix.wav')+bytes(4410)+pcm(root/path.name))
 row.update(reference='I work in a packing factory. '+row['reference'],terms=['packing factory'],sha256=hashlib.sha256(path.read_bytes()).hexdigest())
 rows.append(row)
(dest/'cases.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),'utf8')
