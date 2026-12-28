"""Create once, then check the V0.3 archive and its shared runtime files."""
from pathlib import Path
import hashlib,json,zipfile
p=Path(__file__).resolve().parent
out=p.parent/'SETU-FIR-Extraction-V0.3-Frozen.zip'
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
if not out.exists():
    files=[*p.glob('fir*.py'),*p.glob('verify*.py'),*p.glob('*.js'),p/'server.py',p/'pipeline.py',p/'document.py',p/'shell.tpl',p/'build.py',p/'SETU.html',p/'ocr/read.cjs',p/'ocr/package-lock.json',*p.glob('ocr/*.gz'),*p.glob('fir_v3/*.*'),*p.glob('fir_v2/*.json'),p/'fir_v2/roles.pt',p/'fir_v2/relations.pt',*p.glob('FIR-samples/**/*.*')]
    files=[f for f in files if f.is_file()]
    refs=[p.parent/k/f for k in ('SETU-XLMR','SETU-Evidence-Engine-V1.0/SETU-XLMR') for f in ('model.safetensors','tokenizer.json','encoder.py','fetch_xlr.py')]
    manifest=dict(version='0.3',scope='FIR engine including post-evaluation speculative-language guard. Shared XLM-R files verified externally. Requires the SETU runtime.',included={f.relative_to(p).as_posix():digest(f) for f in files},external={f.relative_to(p.parent).as_posix():digest(f) for f in refs})
    with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED,compresslevel=2) as z:
        z.writestr('manifest.json',json.dumps(manifest,indent=2))
        for f in files:z.write(f,f.relative_to(p))
    out.with_suffix('.sha256').write_text(digest(out)+'  '+out.name+'\n')
assert digest(out)==out.with_suffix('.sha256').read_text().split()[0]
with zipfile.ZipFile(out) as z:
    m=json.loads(z.read('manifest.json'))
    for f,d in m['included'].items():assert sha(z.read(f))==d,f
    for f,d in m['external'].items():assert digest(p.parent/f)==d,f
    print('Verified',len(m['included']),len(m['external']),out.stat().st_size)

