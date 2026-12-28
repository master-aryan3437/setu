from generate import P,phrases
import json,subprocess,sys,hashlib
root=P.parent/'SETU-Evidence-Engine-V1.0'
if hashlib.sha256((root/'sha256.txt').read_bytes()).hexdigest()!='95071195b1ce160deb8c5922118a61d2d070592416e4a390a1aa8177bad23eb7':raise RuntimeError('Unexpected V1 snapshot')
texts=[s for group in phrases for s in group]
data=subprocess.check_output([sys.executable,str(root/'evidence.py')],input=json.dumps(texts).encode())
res=json.loads(data)
assert len(res)==len(texts)
(P/'evidence.json').write_text(json.dumps(dict(zip(texts,res)),ensure_ascii=False,indent=2),encoding='utf8')
print(len(res),'statements scored')
