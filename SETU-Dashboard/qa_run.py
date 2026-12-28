"""Rehearse SETU on a disposable localhost register. Run from the original workspace."""
import os,sys,socket,subprocess,json,urllib.request,time,hashlib
from pathlib import Path
P=Path(__file__).resolve().parent
Q=P/'validation';Q.mkdir(exist_ok=True)
with socket.socket() as s:
    s.bind(('127.0.0.1',0));port=s.getsockname()[1]
session=P/f'session-{port}.json'
assert port!=8765 and not session.exists()
env=dict(os.environ,SETU_PORT=str(port),SETU_QA_PORT=str(port),PYTHONUTF8='1')
url=f'http://127.0.0.1:{port}/api/'
def read(key):return json.load(urllib.request.urlopen(url+key,timeout=10))
def start():
    global process
    process=subprocess.Popen([sys.executable,'-u','server.py'],env=env,cwd=P)
    begin=time.monotonic()
    while time.monotonic()-begin<180:
        assert process.poll() is None
        try:
            flag=read('status')['status']
            if flag=='ready':return round(time.monotonic()-begin,2)
            if flag=='failed':raise RuntimeError('Warm-up failure')
        except OSError:pass
        time.sleep(1)
    raise RuntimeError('Startup timed out')
def stop():
    if process.poll() is None:process.terminate();process.wait(timeout=20)
def run(name):
    print('Running',name,flush=True)
    subprocess.run([sys.executable,'-u',name+'.py'],env=env,cwd=P,check=True)
def invariants(s):
    ids={r['id'] for r in s['rows']}
    assert len(ids)==len(s['rows'])
    assert ids==set(s['screen'])==set(s['buckets'])
    districts={r['id']:r['district'] for r in s['rows']}
    for kind,matches in s['matches'].items():
        assert len(matches)==len({tuple(sorted(p[:2])) for p in matches})
        assert all(a in ids and b in ids and districts[a]!=districts[b] and 0<=score<=1 for a,b,score,queue in matches)
    for l in s['links']:
        assert l['review']==(l['queue']!='held')
        if l['review']:
            assert len(set(l['support']))==3 and l['recurring']
            assert len(set(s['buckets'][rid][0] for rid in l['support']))==3
            assert all(s['screen'][rid] in ['strong','other'] for rid in l['support'])
    return dict(rows=len(ids),pairs=sum(map(len,s['matches'].values())),links=len(s['links']),proposals=sum(l['review'] for l in s['links']))
def digest():return hashlib.sha256((P/'SETU.html').read_bytes()).hexdigest()
if __name__=='__main__':
    run('freeze_fir');run('build');run('fir_tests');run('qa_cases')
    timings={};process=None
    try:
        timings['startup']=start()
        timings['seed']=invariants(read('state'))
        run('qa_regress');run('qa_live')
        snapshot=read('state')
        timings['after']=invariants(snapshot)
        stop()
        timings['restart']=start()
        assert read('state')==snapshot
        run('qa_scan')
        assert read('state')==snapshot
        timings['restart_verified']=True
        timings['dashboard_sha256']=digest()
        (Q/'run.json').write_text(json.dumps(timings,indent=2))
        print('PASS',timings,flush=True)
    finally:
        if process is not None:stop()
        if session.exists():session.unlink()
