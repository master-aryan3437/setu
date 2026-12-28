from pathlib import Path
import sys,json,hashlib,runpy
base=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
for line in (base/'sha256.txt').read_text().splitlines():
    h,k=line.split('  ',1)
    with (base/k).open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=h:raise RuntimeError('Snapshot mismatch '+k)
sys.path[:0]=[str(base/'SETU-Hybrid'),str(base.parent/'.xlrlibs'),str(base.parent/'.e5libs')]
if __name__=='__main__':
    if sys.argv[1:]==['--verify']:print('Snapshot verified')
    elif sys.argv[1:]==['--check']:runpy.run_path(str(base/'SETU-Hybrid/score.py'),run_name='__main__')
    else:
        from score import run
        texts=sys.argv[1:] or json.load(sys.stdin)
        print(json.dumps([{'high_recall':r['Hybrid high recall'],'balanced':r['Hybrid'],'assertion':r['assertion']} for r in run(texts)],indent=2))
