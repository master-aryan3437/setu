from pathlib import Path
import subprocess,sys,json,hashlib
P=Path(__file__).resolve().parent
root=P.parent/'SETU-Evidence-Engine-V1.0'
assert hashlib.sha256((root/'sha256.txt').read_bytes()).hexdigest()=='95071195b1ce160deb8c5922118a61d2d070592416e4a390a1aa8177bad23eb7'
texts=[t for s in (P/'quotes.txt').read_text(encoding='utf8').splitlines() if not s.startswith('@') for t in s.split('|')]
out=json.loads(subprocess.check_output([sys.executable,str(root/'evidence.py')],input=json.dumps(texts).encode()))
assert len(texts)==len(out)
(P/'scores.json').write_text(json.dumps(dict(zip(texts,out)),ensure_ascii=False),encoding='utf8')
print(len(texts),'scored')
