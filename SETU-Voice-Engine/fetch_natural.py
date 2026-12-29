"""Fetch read speech only. Keep audio and original transcripts out of git."""
import tarfile,hashlib,urllib.request,json
from pathlib import Path
base='https://huggingface.co/datasets/google/fleurs/resolve/70bb2e84b976b7e960aa89f1c648e09c59f894dd/data/'
root=Path('natural/local');root.mkdir(exist_ok=True,parents=True)
for lang in ['mr','hi']:
 url=base+lang+'_in/'
 meta=root/(lang+'.tsv')
 if not meta.exists():meta.write_bytes(urllib.request.urlopen(url+'dev.tsv',timeout=90).read())
 names={r.split('\t')[1] for r in meta.read_text('utf8').splitlines()}
 if all((root/n).exists() for n in names):continue
 with urllib.request.urlopen(url+'audio/dev.tar.gz?download=true',timeout=120) as response,tarfile.open(fileobj=response,mode='r|gz') as tar:
    for member in tar:
        name=Path(member.name).name
        if member.isfile() and name in names and member.size<5000000:
            (root/name).write_bytes(tar.extractfile(member).read())
 print(lang,len(names),flush=True)
