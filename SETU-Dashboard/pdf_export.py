"""Local Chromium renderer. Accept a scope and saved review only, never HTML or a URL."""
from pathlib import Path
import sys,json,threading
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'.setutest'))
gate=threading.Lock()
def export(body,state):
    from playwright.sync_api import sync_playwright
    if not isinstance(body,dict) or body.get('kind') not in ['case','pair','network','atlas']:raise ValueError('Unknown report type.')
    for k,limit in [('key',200),('caption',220),('stamp',40)]:
        if not isinstance(body.get(k),str) or len(body[k])>limit:raise ValueError('Check the report scope.')
    ids=body.get('ids')
    if not isinstance(ids,list) or len(ids)>100 or not all(isinstance(i,str) and i in {r['id'] for r in state['rows']} for i in ids):raise ValueError('Reload the register and try again.')
    review=body.get('review')
    if review is not None and (not isinstance(review,dict) or not all(isinstance(review.get(k),str) and len(review[k])<=n for k,n in [('decision',50),('notes',1200),('time',40)])):raise ValueError('Invalid saved review.')
    if not gate.acquire(False):raise ValueError('Another report is rendering. Please retry shortly.')
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(channel='chrome',headless=True)
            try:
                tab=browser.new_page(viewport=dict(width=1400,height=1000),offline=True)
                tab.route('**/*',lambda route:route.abort())
                tab.set_content((P/'SETU.html').read_text(encoding='utf8'))
                tab.emulate_media(media='print')
                tab.evaluate('([s,q])=>{update(s);renderBrief(q)}',[state,body])
                tab.evaluate('document.fonts.ready')
                if not tab.evaluate("Array.from(document.querySelectorAll('.sheetBody')).every(n=>n.scrollHeight<=n.clientHeight+2)"):raise ValueError('Report overflow. Use the print preview.')
                return tab.pdf(format='A4',prefer_css_page_size=True,print_background=True,tagged=True)
            finally:browser.close()
    finally:gate.release()
