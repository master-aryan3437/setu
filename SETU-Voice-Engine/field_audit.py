"""Evaluate consented, manually labelled single-speaker clips on this computer."""
from pathlib import Path
import json,csv,sys
from voice import decode
from hybrid_voice import run,compare
from score import distance
from review import tokens
from robust import markers
from natural_rules import evaluate
base=Path('natural/local/field')
base.mkdir(parents=True,exist_ok=True)
source=base/'clips.csv'
if not source.exists():
    source.write_text('file,language,dialect,style,permission,reference\n','utf8')
    sys.exit('Created '+str(source)+'. Add consented fictional recordings and independent references.')
with source.open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
result=[]
for r in rows:
    path=(base/r['file']).resolve()
    if path.parent!=base.resolve() or r['permission']!='yes' or r['language'] not in ('mr','hi') or not r['reference'].strip():raise ValueError('Check permission, local filename, language and transcript')
    parts=run(decode(path.read_bytes()),r['language'],enhanced=True,robust_mode=True)
    ref=tokens(r['reference'])
    a=' '.join(s['text'] for s in parts)
    d=' '.join(s['filtered'] for s in parts)
    result.append(dict(dialect=r['dialect'] or 'unlabelled',style=r['style'],words=len(ref),shared_errors=distance(ref,tokens(a)),filtered_errors=distance(ref,tokens(d)),v5_flags=[evaluate(s['text'],s['alternative'],s['unpadded'])['issues'] for s in parts],v6_flags=[s['comparison']['issues'] for s in parts]))
(base/'metrics.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf8')

