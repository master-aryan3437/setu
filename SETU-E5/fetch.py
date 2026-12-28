from pathlib import Path
import hashlib, urllib.request, time
ROOT=Path(__file__).resolve().parent/'weights'
REV='d128750597153bb5987e10b1c3493a34e5a4502a'
FILES={'tokenizer.json':'62c24cdc13d4c9952d63718d6c9fa4c287974249e16b7ade6d5a85e7bbb75626',
       'model_qint8_avx512_vnni.onnx':'2523551878658b305550d8759443822dbfda9ed9c8012ef2c354ba2c5b9de503'}
def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
if __name__=='__main__':
    ROOT.mkdir(exist_ok=True)
    for name,h in FILES.items():
        dst=ROOT/name
        if dst.exists() and digest(dst)==h:continue
        tmp=ROOT/(name+'.partial')
        for attempt in range(3):
            try:
                url=f'https://huggingface.co/intfloat/multilingual-e5-base/resolve/{REV}/onnx/{name}?download=true'
                with urllib.request.urlopen(url,timeout=90) as r,tmp.open('wb') as f:
                    while buf:=r.read(1024**2):
                        f.write(buf)
                        if f.tell()%(32*1024**2)==0:print(f.tell(),flush=True)
                if digest(tmp)!=h:raise ValueError('Unexpected checksum')
                tmp.replace(dst);print(name,'verified',flush=True);break
            except Exception as e:
                print(str(e),flush=True)
                if attempt==2:raise
                time.sleep(3)
