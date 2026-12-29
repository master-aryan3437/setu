from pathlib import Path
import hashlib,json,sys
root=Path(__file__).resolve().parent
manifest=json.loads((root/'challenge-candidate.json').read_text('utf8'))
def verify(items,base):
    bad=[]
    for name,expected in items.items():
        path=base/name
        if not path.is_file():
            bad.append(name)
            continue
        with path.open('rb') as stream:
            if hashlib.file_digest(stream,'sha256').hexdigest()!=expected:bad.append(name)
    if bad:raise SystemExit('Missing or modified files: '+', '.join(bad))
    print('SHA-256 verified',len(items),'files')
verify(manifest['files'],root.parent)
if '--models' in sys.argv:verify(manifest['models'],root/'models')
