from pathlib import Path
import sys,json
P=Path(__file__).resolve().parent
sys.path[:0]=[str(P.parent/'.setutest'),str(P/'vendor')]
from playwright.sync_api import sync_playwright
import pypdfium2 as pdf
from PIL import Image
def verify(path,expected):
    doc=pdf.PdfDocument(path)
    alltext=[]
    gallery=Image.new('RGB',(3*380,((len(doc)+2)//3)*535),'#b0babe')
    for n,pg in enumerate(doc):
        t=pg.get_textpage().get_text_bounded()
        alltext.append(t)
        print(n+1,len(t),t[90:145].strip(),flush=True)
        assert 'SETU' in t and f'{n+1} / {len(doc)}' in t
        gallery.paste(pg.render(scale=.628).to_pil(),(n%3*380,n//3*535))
    gallery.save(P/(path.stem+'-check.png'))
    for token in expected:assert token in '\n'.join(alltext),token
    doc.close()
with sync_playwright() as pw:
    b=pw.chromium.launch(channel='chrome',headless=True)
    for url in ['http://127.0.0.1:8765/',(P/'SETU.html').as_uri()]:
        page=b.new_page(viewport=dict(width=1440,height=920))
        page.set_default_timeout(13000)
        errors=[]
        page.on('pageerror',lambda e:(errors.append(str(e)),print(e,flush=True)))
        page.goto(url)
        def click(t):page.get_by_role('button',name=t,exact=True).first.click()
        if url.startswith('http'):page.get_by_text('Live · local').first.wait_for()
        click('Inspect link →')
        page.locator('#notes').fill('Synthetic review. Confirm source independence before relying on the repeated contact.')
        page.locator('#decision').select_option(label='Needs corroboration');click('Save review')
        click('Investigation PDF')
        assert 'Synthetic review.' not in page.locator('#briefLayer').inner_text()
        page.locator('#briefTools input').check()
        assert 'Synthetic review.' in page.locator('#briefLayer').inner_text()
        if url.startswith('http'):
            path=P/'SETU-Agency-Review.pdf'
            with page.expect_download(timeout=100000) as ev:
                with page.expect_response('**/api/report',timeout=100000) as result:click('Download PDF')
                if not result.value.ok:raise RuntimeError(result.value.text())
            ev.value.save_as(str(path))
            verify(path,['AG-0ECD263F028','SIM-FA32E972424','7.520','Synthetic review.','0.977','Solapur'])
        click('Close')
        for kind,id in [('case','SIM-FA32E972424'),('pair','incident|SIM-274CA887C14|SIM-3D74A6C295D'),('network','21'),('atlas','')]:
            page.evaluate('([k,i])=>go(k,i)',[kind,id])
            click('Investigation PDF')
            count=page.locator('.sheet').count()
            print(url[:4],kind,count,flush=True)
            assert count>=2
            assert 'Network connections' in page.locator('#briefLayer').inner_text()
            assert 'Reported geography' in page.locator('#briefLayer').inner_text()
            assert page.evaluate("Array.from(document.querySelectorAll('.sheetBody')).every(n=>n.scrollHeight<=n.clientHeight+2 && n.scrollWidth<=n.clientWidth+2)")
            if kind=='case' and url.startswith('file'):
                path=P/'SETU-Case-Review.pdf'
                page.pdf(path=str(path),print_background=True,prefer_css_page_size=True)
                verify(path,['SIM-FA32E972424','Satara','Nagpur'])
            click('Close')
        assert not errors
        page.close()
    b.close()
print('PASS')

