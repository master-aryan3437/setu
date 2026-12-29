from pathlib import Path
import json,urllib.request,base64,os
P=Path(__file__).resolve().parent
url='http://127.0.0.1:'+os.environ.get('SETU_PORT','8777')
for engine in ('v2','plain'):
 data=dict(synthetic=True,consent=True,engine=engine,language='hi',data=base64.b64encode((P/'benchmark/hi01.wav').read_bytes()).decode())
 req=urllib.request.Request(url+'/api/voice',json.dumps(data).encode(),{'Origin':url,'Content-Type':'application/json'})
 result=json.load(urllib.request.urlopen(req,timeout=320))
 assert result['engine']==engine and result['language']=='hi'
 assert all('cues' in s and 'places' in s for s in result['segments'])
 print(engine, [s['text'] for s in result['segments']],flush=True)
