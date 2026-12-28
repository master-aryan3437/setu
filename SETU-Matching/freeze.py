from pathlib import Path
import sys,hashlib,json,shutil,importlib.metadata as meta
root=Path(__file__).resolve().parent.parent
dest=root/'SETU-Evidence-Engine-V1.0'
dest.mkdir(exist_ok=False)
def digest(f):
    with f.open('rb') as s:return hashlib.file_digest(s,'sha256').hexdigest()
files={
'SETU-Hybrid':'hybrid.py score.py assertion.joblib selection.json live_results.json test_live_xlm.npy test_single.npy',
'SETU-XLMR':'encoder.py train.py predict.py fetch_xlr.py metrics.py selection.json config.json tokenizer.json model.safetensors best.safetensors',
'SETU-E5':'e5.py encode.py fetch.py weights/tokenizer.json weights/model_qint8_avx512_vnni.onnx',
'SETU-Evidence-v2.1':'make21.py e5_lr_v21.joblib data/label_order.json data/test.jsonl',
'SETU-Evidence-v2':'cache.py build.py',
'SETU-Evidence-7K':'data/label_order.json',
'SETU-baseline':'selection.json baseline.py'}
for folder,paths in files.items():
    for p in paths.split():
        f=root/folder/p
        target=dest/folder/p
        target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(f,target)
        assert digest(f)==digest(target)
sys.path[:0]=[str(root/k) for k in ['.e5libs','.xlrlibs']]
deps=['torch','tokenizers','safetensors','numpy','scipy','onnxruntime','scikit-learn','joblib']
(dest/'requirements.txt').write_text(''.join(n+'=='+meta.version(n)+'\n' for n in deps))
(dest/'release.json').write_text(json.dumps(dict(name='SETU Evidence Engine',version='1.0',python=sys.version,default='Hybrid high recall',alternative='Hybrid',dataset='V2.1',training_hashes={k:digest(root/'SETU-Evidence-v2.1/data'/k) for k in ['train.jsonl','validation.jsonl','test.jsonl']}),indent=2))
shutil.copyfile(Path(__file__).with_name('release_cli.py'),dest/'evidence.py')
(dest/'README.md').write_text("""# SETU Evidence Engine V1.0

This snapshot contains the trained weights, tokenizers, code, selected thresholds and a seven-language smoke test. It shares the installed Python libraries with the local project. The development folders can evolve independently. The manifest detects file changes. Keep this copy unchanged and create a new directory for later versions.

Run python evidence.py --verify to check hashes and python evidence.py --check to verify saved decisions. Supply a short passage as a quoted argument to see both settings. The first setting uses high recall. Scores describe language in a passage. Never use a missing label to dismiss a help request or interpret a flag as proof of trafficking. This synthetic prototype has no police system connection.
""",encoding='utf8')
(dest/'sha256.txt').write_text(''.join(digest(p)+'  '+p.relative_to(dest).as_posix()+'\n' for p in sorted(dest.rglob('*')) if p.is_file()))
print('Frozen',digest(dest/'sha256.txt'),flush=True)
