from pathlib import Path
import json
P=Path(__file__).resolve().parent
payload={key:json.loads((P/(file+'.json')).read_text(encoding='utf8')) for key,file in [('geo','map'),('seed','seed'),('example','example'),('replay','example_result'),('second','second'),('follow','second_result')]}
payload['license']=(P/'map-license.txt').read_text(encoding='utf8')
js='\n'.join((P/file).read_text(encoding='utf8') for file in ('app.js','upload.js','voice.js','map.js','brief.js','views.js'))
out=(P/'shell.tpl').read_text(encoding='utf8').replace('</style>',(P/'map.css').read_text(encoding='utf8')+(P/'brief.css').read_text(encoding='utf8')+'</style>').replace('__CODE__',js).replace('__SEED__',json.dumps(payload,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c'))
(P/'SETU.html').write_text(out,encoding='utf8')
print(len(out))
