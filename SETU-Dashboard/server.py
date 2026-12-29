"""SETU dashboard. Localhost only. Synthetic demonstrations only."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import threading,traceback,webbrowser,sys,os,json,secrets,time,datetime,subprocess,base64
from pathlib import Path
P=Path(__file__).resolve().parent
def read(f):return json.loads(f.read_text(encoding='utf8'))
port=int(os.environ.get('SETU_PORT','8765'))
url=f'http://127.0.0.1:{port}'
snapshot=P/f'session-{port}.json'
state=read(snapshot if snapshot.exists() else P/'seed.json')
ready='warming';lock=threading.Lock()
reader=threading.Lock()
def warm():
    global model,ready
    try:
        import pipeline
        model=pipeline
        model.warm()
        model.scores.update(state['scores'])
        if any(state['scores'][r['statement']]['assertion']=='MIXED' and state['screen'][r['id']]!='check wording' for r in state['rows']):
            refreshed=model.compute(state['rows'])
            state.update(refreshed)
        ready='ready'
    except Exception:
        traceback.print_exc();ready='failed'
def clean(data):
    if not isinstance(data,dict) or data.get('synthetic') is not True:raise ValueError('Use fictional data only.')
    def field(key,limit=75):
        val=data.get(key) or ''
        if not isinstance(val,str) or len(val)>limit:raise ValueError('Check '+key+' length.')
        return val.strip() or None
    def district(key):
        v=field(key)
        if v and v not in state['districts']:raise ValueError('Select a district.')
        return v
    person={k:field(k) for k in ['given','surname','relative','contact','mark']}
    person['home']=district('home')
    age=field('age',3)
    if age and (not age.isdecimal() or not 18<=int(age)<=100):raise ValueError('Use a fictional adult aged 18–100.')
    person['age']=int(age) if age else None
    inc={k:field(k) for k in ['date','agency','vehicle','pickup','worksite','sector','recruiter']}
    for k in ['origin','destination']:inc[k]=district(k)
    if inc['date']:
        try:inc['date']=datetime.date.fromisoformat(inc['date']).isoformat()
        except ValueError:raise ValueError('Use a valid journey date.')
    statement=field('statement',1200)
    if not statement or not district('district'):raise ValueError('A statement and reporting district are required.')
    lang=field('language')
    if lang not in ['en','hi','mr']:raise ValueError('Choose English, Marathi or Hindi.')
    recruitment=district('recruitment')
    source=field('recruitmentNote',240)
    if bool(recruitment)!=bool(source):raise ValueError('Give both recruitment district and its source note, or leave both blank.')
    return dict(id='DEMO-'+secrets.token_hex(5).upper(),person=person,incident=inc,synthetic=True,district=district('district'),language=lang,statement=statement,recruitment=dict(place=recruitment,note=source) if recruitment else None)
class Handler(BaseHTTPRequestHandler):
    def reply(self,obj,code=200,mime='application/json; charset=utf-8'):
        b=obj if isinstance(obj,bytes) else json.dumps(obj,ensure_ascii=False,separators=(',',':')).encode()
        self.send_response(code)
        self.send_header('Content-Type',mime);self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; media-src 'self' blob:; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.send_header('Content-Length',str(len(b)))
        try:
            self.end_headers()
            self.wfile.write(b)
        except ConnectionError:
            # The browser left while local inference was running.
            self.close_connection=True
    def do_GET(self):
        if self.headers.get('Host')!='127.0.0.1:'+str(port):return self.reply({},403)
        path=self.path.split('?')[0]
        if path=='/':return self.reply((P/'SETU.html').read_bytes(),mime='text/html; charset=utf-8')
        if path=='/api/state':return self.reply(state)
        if path=='/api/status':return self.reply(dict(status=ready,app='SETU'))
        if path=='/favicon.ico':return self.reply(b'',204)
        self.reply({},404)
    def do_POST(self):
        global state
        if self.headers.get('Host')!=url[7:] or self.headers.get('Origin')!=url or self.headers.get('Content-Type')!='application/json':return self.reply({},403)
        if self.path=='/api/report':
            try:
                from pdf_export import export
                n=int(self.headers.get('Content-Length','0'))
                if not 0<n<=20000:raise ValueError('Invalid report request.')
                pdf=export(json.loads(self.rfile.read(n)),state)
            except ValueError as e:return self.reply(dict(error=str(e)[:140]),400)
            except Exception:
                traceback.print_exc()
                return self.reply(dict(error='Local PDF service unavailable. Use Print / Save as PDF.'),503)
            return self.reply(pdf,200,'application/pdf')
        if self.path=='/api/voice':
            if not reader.acquire(False):return self.reply(dict(error='Another input is processing.'),409)
            try:
                n=int(self.headers.get('Content-Length','0'))
                if not 0<n<14100000:raise ValueError()
                body=json.loads(self.rfile.read(n))
                if not isinstance(body,dict) or body.get('synthetic') is not True or body.get('consent') is not True:raise ValueError()
                lang=body.get('language')
                if lang not in ('auto','mr','hi','en'):raise ValueError()
                raw=base64.b64decode(body['data'],validate=True)
                if not 0<len(raw)<=10485760:raise ValueError()
                engine=body.get('engine','v1')
                if engine not in ('v1','small2','v2','plain','indic','hybrid','v5','v6'):raise ValueError()
                folder=P.parent/'SETU-Voice-Engine'
                worker=folder/'.venv'/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
                result=subprocess.run([str(worker),str(folder/'voice.py'),lang,engine],input=raw,capture_output=True,timeout=600 if engine in ("hybrid","v5","v6") else 300,check=True)
                report=json.loads(result.stdout)
                return self.reply(report,400 if 'error' in report else 200)
            except (ValueError,KeyError,TypeError):return self.reply(dict(error='Check consent, language and audio size.'),400)
            except subprocess.TimeoutExpired:return self.reply(dict(error='Timed out. Try a shorter clip.'),408)
            except Exception:return self.reply(dict(error='Local transcription unavailable. Check voice setup and model files.'),503)
            finally:reader.release()
        if self.path=='/api/extract':
            if not reader.acquire(False):return self.reply(dict(error='Another file is being read.'),409)
            try:
                n=int(self.headers.get('Content-Length','0'))
                if not 0<n<7100000:raise ValueError()
                body=json.loads(self.rfile.read(n))
                if not isinstance(body,dict) or body.get('synthetic') is not True:raise ValueError()
                kind=body.get('kind');lang=body.get('language')
                if kind not in ['pdf','txt','docx','png','jpeg','jpg'] or lang not in ['auto','en','mr','hi']:raise ValueError()
                b=base64.b64decode(body['data'],validate=True)
                if not 0<len(b)<=5242880:raise ValueError()
                v3=body.get('engine')=='v3'
                result=subprocess.run([sys.executable,str(P/'document.py'),kind,lang,'1' if body.get('force') else '0']+(['--review'] if v3 else []),input=b,capture_output=True,timeout=110,check=True)
                report=json.loads(result.stdout)
                if (v3 or body.get('narrative') is True) and 'error' not in report:
                    if ready!='ready':return self.reply(dict(error='Wait for Live · local.'),503)
                    if not lock.acquire(False):return self.reply(dict(error='Analysis busy. Retry shortly.'),409)
                    try:
                        if v3:from fir3_live import enrich
                        else:from fir_live import enrich
                        report=enrich(report,model.encoder)
                    except ValueError as exc:return self.reply(dict(error=str(exc)),400)
                    except Exception:
                        traceback.print_exc()
                        return self.reply(dict(error='Narrative model failed. Check the SETU terminal.'),500)
                    finally:lock.release()
                for key in report.get('ocrConflicts',{}):
                    report['fields'].pop(key,None)
                    report['sources'].pop(key,None)
                return self.reply(report,400 if 'error' in report else 200)
            except Exception:return self.reply(dict(error='Unable to process file. Try a smaller, readable document under 5 MB.'),400)
            finally:reader.release()
        if self.path!='/api/analyse':return self.reply({},404)
        if ready!='ready':return self.reply(dict(error='The local models are still starting.'),503)
        if not lock.acquire(False):return self.reply(dict(error='Another analysis is running. Please retry shortly.'),409)
        try:
            n=int(self.headers.get('Content-Length','0'))
            if n<1 or n>16000:raise ValueError('Invalid request size.')
            body=json.loads(self.rfile.read(n))
            row=clean(body)
            if body.get('voiceReviewed')=='yes':
                row['voice']=True
                engine=body.get('voiceEngine','v1')
                if engine not in ('v1','small2','v2','plain','indic','hybrid','v5','v6'):raise ValueError('Invalid voice source.')
                row['voiceEngine']=engine
            new=model.analyse(state['rows'],row)
            tmp=snapshot.with_suffix('.tmp')
            tmp.write_text(json.dumps(new,ensure_ascii=False,separators=(',',':')),encoding='utf8')
            tmp.replace(snapshot);state=new
            self.reply(new)
        except ValueError as ex:self.reply(dict(error=str(ex)),400)
        except Exception:
            traceback.print_exc();self.reply(dict(error='Analysis failed. See the local SETU terminal.'),500)
        finally:lock.release()
    def log_message(self,*args):pass
if __name__=='__main__':
    try:httpd=ThreadingHTTPServer(('127.0.0.1',port),Handler)
    except OSError:
        from urllib.request import urlopen
        if json.load(urlopen(url+'/api/status',timeout=3)).get('app')=='SETU':
            if '--open' in sys.argv:webbrowser.open(url)
            sys.exit(0)
        raise
    print('SETU synthetic dashboard',url,'Keep this terminal open. Ctrl+C stops the server.',flush=True)
    threading.Thread(target=warm,daemon=True).start()
    if '--open' in sys.argv:webbrowser.open(url)
    try:httpd.serve_forever()
    except KeyboardInterrupt:pass
    finally:httpd.server_close()
