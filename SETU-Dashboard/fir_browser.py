from fir_tests import *
import os,time,html,urllib.request,socket
sys.path.insert(0,str(P.parent/'.setutest'))
from playwright.sync_api import sync_playwright
def run():
 with sync_playwright() as pw:
    browser=pw.chromium.launch(channel='chrome',headless=True)
    page=browser.new_page(viewport={'width':1350,'height':950})
    for lang,t in samples.items():
        page.set_content('<meta charset="UTF-8"><style>body{margin:0}article{box-sizing:border-box;padding:34px;width:780px;font:19px/1.8 "Nirmala UI",Arial;white-space:pre-wrap;color:#142944;border-top:10px solid #08796b}</style><article>'+html.escape(t)+'</article>')
        b=page.pdf(format='A4',print_background=True)
        (out/(lang+'.pdf')).write_bytes(b)
        a=decode(b,'pdf','auto')
        print('PDF',lang,len(a['fields']),a['warnings'],a['text'][:120],flush=True)
        if a['fields']!=extract(t)['fields']:print('diff',[(k,v,a['fields'].get(k)) for k,v in extract(t)['fields'].items() if a['fields'].get(k)!=v],flush=True)
        if lang=='mr':page.locator('article').screenshot(path=str(out/'mr.png'))
    logs=[]
    page.on('pageerror',lambda e:logs.append(str(e)))
    page.goto(url)
    page.get_by_text('Live · local').first.wait_for(timeout=90000)
    for filename in ('mr.png','hi.docx','en.pdf','mr.pdf'):
        page.get_by_role('button',name='New complaint',exact=True).first.click()
        page.locator('#firFile').set_input_files(str(out/filename))
        page.locator('#firLanguage').select_option(filename[:2])
        page.locator('#firSafe').check()
        page.locator('#readFir').click()
        page.locator('#readFir:enabled').wait_for(timeout=90000)
        print(filename,page.locator('#firMessage').inner_text(),flush=True)
        if filename=='mr.png':
            print(page.locator('#firPreview').inner_text()[:560],flush=True)
            page.screenshot(path=str(P/'fir-preview.png'))
            continue
        page.locator('#applyFir').click()
        fields=page.evaluate("Object.fromEntries(new FormData(document.querySelector('#complaint')))")
        assert all(fields[k]==v for k,v in extract(samples[filename[:2]])['fields'].items()),fields
        if filename=='hi.docx':
            page.set_viewport_size({'width':390,'height':850})
            print('mobile',page.evaluate('document.documentElement.scrollWidth'),flush=True)
            page.set_viewport_size({'width':1350,'height':950})
            continue
        page.locator('#fiction').check()
        page.locator('#submit').click()
        page.get_by_text('Exploitation evidence',exact=True).wait_for(timeout=90000)
        main=page.locator('main').inner_text()
        print(main[:170],flush=True)
        if filename=='en.pdf':assert 'Person matches · 1' in main and 'Journey matches · 2' in main
        else:assert '1 new agency proposal ' in main
    assert not logs,logs
    browser.close()
if __name__=='__main__':
 with socket.socket() as sock:
    sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
 url=f'http://127.0.0.1:{port}'
 server=subprocess.Popen([sys.executable,'-u',str(P/'server.py')],env=dict(os.environ,SETU_PORT=str(port)))
 try:
    time.sleep(2);run()
 finally:
    server.terminate();server.wait()
    (P/f'session-{port}.json').unlink(missing_ok=True)

