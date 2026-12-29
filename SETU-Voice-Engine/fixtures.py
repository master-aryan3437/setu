"""Deterministic fictional speech fixtures. Generate from this folder on Windows."""
from pathlib import Path
import ctypes as c,wave,json,hashlib
d=Path('.venv/speech-test/espeakng_loader').resolve()
lib=c.CDLL(str(d/'espeak-ng.dll'))
sr=lib.espeak_Initialize(2,0,str(d).encode(),0)
assert sr>0
@c.CFUNCTYPE(c.c_int,c.c_void_p,c.c_int,c.c_void_p)
def receive(data,count,events):
 if data:buf.extend(c.string_at(data,count*2))
 return 0
lib.espeak_SetSynthCallback(receive)
cases={
'mr':[
('मला दोन महिने पगार मिळाला','नाही',''),
('त्याने मला धमकी दिली','नाही',''),
('मी पुणे येथे काम केले','नाही','पुणे'),
('रवी पाटील यांनी मला नाशिकला जॉब दिला','नाही','रवी पाटील|नाशिकला|जॉब'),
('मला बाहेर जाण्याची परवानगी होती','नव्हती','')],
'hi':[
('मुझे दो महीने का वेतन मिला','नहीं',''),
('उसने मुझे धमकी दी','नहीं',''),
('मैंने पुणे में काम किया','नहीं','पुणे'),
('रवि पाटिल ने मुझे नाशिक में जॉब दी','नहीं','रवि पाटिल|नाशिक|जॉब'),
('मुझे बाहर जाने की अनुमति थी','नहीं','')]}
root=Path('benchmark');root.mkdir(exist_ok=True)
rows=[]
for lang,pairs in cases.items():
 assert lib.espeak_SetVoiceByName(lang.encode())==0
 for i,(base,cue,terms) in enumerate(pairs):
    lib.espeak_SetParameter(1,[135,145,125,140,130][i],0)
    for neg in (0,1):
        words=base.split()
        if neg:
            if lang=='hi':words.insert(-1,cue)
            elif i==4:words[-1]=cue
            else:words.append(cue)
        phrase=' '.join(words)+('।' if lang=='hi' else '.')
        buf=bytearray();msg=phrase.encode()
        assert lib.espeak_Synth(msg,len(msg)+1,0,1,0,1,0,0)==0
        path=root/f'{lang}{i}{neg}.wav'
        with wave.open(str(path),'wb') as w:
            w.setparams((1,2,sr,0,'NONE','NONE'));w.writeframes(buf)
        rows.append(dict(id=path.stem,language=lang,reference=phrase,negative=neg,terms=terms.split('|') if terms else [],sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
(root/'cases.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),'utf8')
