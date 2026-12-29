import hashlib,json,urllib.request
from pathlib import Path
repo="remiai3/STT_MODELS_FOR_APP"
root=Path(__file__).resolve().parent/"models"/"indic"
root.mkdir(exist_ok=True,parents=True)
with urllib.request.urlopen("https://huggingface.co/api/models/"+repo+"/revision/667748c1d78e6d9265e8c4cba804095842e99047?blobs=true",timeout=60) as response:
    info=json.load(response)
for item in info["siblings"]:
    name=item["rfilename"]
    if name not in ("indic_conformer_tokens.txt","indic_conformer_mr.onnx","indic_conformer_hi.onnx"): continue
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

