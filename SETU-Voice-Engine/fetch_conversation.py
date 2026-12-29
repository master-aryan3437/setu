"""Public CC-BY community tagged conversational subset. No people or speaker IDs in reports."""
import pyarrow.parquet as pq,hashlib,json,urllib.request as u
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
repo='WhissleAI/indicvoices_mr_tagged_transcripts'
rev='3737a4e2456fcc40cd65f8da42ca2ed97770aa69'
base=f'https://huggingface.co/datasets/{repo}/resolve/{rev}/'
root=Path('natural/local/conversation');root.mkdir(exist_ok=True,parents=True)
p=Path('.venv/iv.parquet')
if not p.exists():u.urlretrieve(base+'dataset.parquet',p)
assert hashlib.sha256(p.read_bytes()).hexdigest()=='b3855d249406115efa7c8487b893a1a468b0cc92f06c2258c9406e2ca2d86581'
data=pq.read_table(p).to_pylist()
meta=json.load(u.urlopen('https://huggingface.co/api/datasets/'+repo+'/revision/'+rev+'?blobs=true'))
hashes={x['rfilename'].split('/')[-1]:x.get('lfs',{}).get('sha256') for x in meta['siblings']}
rows=[];seen={}
for group,targets,limit in [('variant',{'नाय','नाई','नाईये','नाईए','नायी'},8),('standard',{'नाही'},4),('control',set(),4)]:
 n=0
 for i,r in enumerate(data):
    raw=r['text'];ref=raw.split(' INTENT_')[0].strip();name=Path(r['audio']).name
    if 'INTENT_CONVERSATION' not in raw or not 3<r['duration']<9 or 'ENTITY_' in raw or 'AGE_' not in raw or not hashes.get(name):continue
    if any(c.isdigit() for c in ref) or '_' in ref or seen.get((group,name.split('_')[0]),0)>=2:continue
    if targets and not targets.intersection(ref.split()):continue
    if not targets and any(w.startswith(('न','मत','बिना')) for w in ref.split()):continue
    key=(group,name.split('_')[0]);seen[key]=seen.get(key,0)+1
    rows.append(dict(id=str(i),group=group,ref=ref,file=name,sha=hashes[name]));n+=1
    if n==limit:break
 print(group,n)
def fetch(r):
 path=root/(r['id']+'.wav')
 if not path.exists():u.urlretrieve(base+'audio_files/'+r['file'],path)
 assert hashlib.sha256(path.read_bytes()).hexdigest()==r['sha']
with ThreadPoolExecutor(3) as pool:list(pool.map(fetch,rows))
(root/'rows.json').write_text(json.dumps(rows,ensure_ascii=False),'utf8')
