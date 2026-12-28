"""Isolated submission check. Never writes to the presentation port."""
from pathlib import Path
import socket,subprocess,os,sys,json,time,urllib.request
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'.setutest'))
from playwright.sync_api import sync_playwright
with socket.socket() as sock:
    sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
url=f'http://127.0.0.1:{port}'
server=subprocess.Popen([sys.executable,'-u',str(P/'server.py')],env=dict(os.environ,SETU_PORT=str(port)))
try:
 time.sleep(2)
 with sync_playwright() as pw:
    b=pw.chromium.launch(channel='chrome',headless=True)
    page=b.new_page()
    page.set_default_timeout(12000)
    page.goto(url)
    page.get_by_text('Live · local').first.wait_for(timeout=100000)
    def click(name):page.get_by_role('button',name=name,exact=True).first.click()
    click('New complaint');click('Load Pune example')
    page.locator('[name=recruitment]').select_option('Wardha')
    page.locator('[name=recruitmentNote]').fill('Fictional recruitment event in Wardha.')
    page.locator('#fiction').check()
    page.locator('#submit').click()
    page.get_by_text('Exploitation evidence',exact=True).wait_for(timeout=90000)
    click('Map report');click('Recruitment')
    assert '1 reports' in page.locator('.geoStats').inner_text() or '1 report ' in page.locator('.geoStats').inner_text()
    assert 'Fictional recruitment event in Wardha.' in page.locator('#geoDetail').inner_text()
    click('Reset map');click('Recruitment')
    assert '9 reports' in page.locator('.geoStats').inner_text()
    page.reload();click('Investigation map');click('Recruitment')
    page.get_by_text('9 reports',exact=False).first.wait_for()
    print('PASS persisted recruitment source and map update',flush=True)
    b.close()
finally:
 server.terminate();server.wait()
 (P/f'session-{port}.json').unlink(missing_ok=True)
