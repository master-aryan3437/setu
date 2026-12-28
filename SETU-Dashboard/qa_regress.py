"""Run pre-existing read-only browser tests against the clean QA session."""
import os,sys,time,json,urllib.request
from pathlib import Path
P=Path(__file__).resolve().parent
url='http://127.0.0.1:'+os.environ.get('SETU_QA_PORT','8871')
assert not url.endswith(':8765')
def count():return len(json.load(urllib.request.urlopen(url+'/api/state'))['rows'])
assert count()==481
results={}
for test in ['test_map','test_brief','verify_narrative','verify_v3']:
    print(test,flush=True)
    file=P/(test+'.py')
    src=file.read_text(encoding='utf8').replace('http://127.0.0.1:8765',url)
    start=time.monotonic()
    try:exec(compile(src,str(file),'exec'),dict(__file__=str(file),__name__='__main__'))
    except Exception:
        import traceback
        traceback.print_exc()
        results[test]='failed'
    else:results[test]=round(time.monotonic()-start,2)
    (P/'validation/browser.json').write_text(json.dumps(results,indent=2))
assert count()==481
print(results)
assert 'failed' not in results.values()
