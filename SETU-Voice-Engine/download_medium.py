import hashlib,json,urllib.request
from pathlib import Path
repo="Systran/faster-whisper-medium"
root=Path(__file__).resolve().parent/"models"/"medium"
root.mkdir(exist_ok=True,parents=True)
with urllib.request.urlopen("https://huggingface.co/api/models/"+repo+"/revision/08e178d48790749d25932bbc082711ddcfdfbc4f?blobs=true",timeout=60) as response:
    info=json.load(response)
for item in info["siblings"]:
    name=item["rfilename"]
    if name not in ("config.json","tokenizer.json","vocabulary.txt","model.bin"): continue
    path=root/name
    def valid(p):
        if not p.exists() or p.stat().st_size!=item["size"]:return False
        if "lfs" in item:
            with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()==item["lfs"]["sha256"]
        return hashlib.sha1(("blob %d\0"%item["size"]).encode()+p.read_bytes()).hexdigest()==item["blobId"]
    if valid(path):continue
    tmp=path.with_suffix(".partial")
    urllib.request.urlretrieve(f"https://huggingface.co/{repo}/resolve/{info['sha']}/{name}?download=true",tmp)
    if not valid(tmp):raise ValueError(name)
    tmp.replace(path)
    print(name,flush=True)
print(info["sha"])


