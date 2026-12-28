from pathlib import Path
import sys,json
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'.setutest'))
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
 browser=pw.chromium.launch(channel='chrome',headless=True)
 for url in [(P/'SETU.html').as_uri(),'http://127.0.0.1:8765']:
    page=browser.new_page(viewport=dict(width=1480,height=1000))
    page.set_default_timeout(5000)
    errors=[]
    page.on('pageerror',lambda e:(errors.append(str(e)),print(e,flush=True)))
    page.goto(url)
    def click(t):page.get_by_role('button',name=t,exact=True).first.click()
    def stats():return page.locator('.geoStats').inner_text()
    def shot(n):page.screenshot(path=str(P/(n+'.png')))
    if url.startswith('http'):page.get_by_text('Live · local').first.wait_for()
    click('Investigation map');print(url,stats(),flush=True);shot('map-preview')
    assert page.locator('#mapCanvas path[fill-rule]').count()==36
    click('+');click('−')
    page.locator('.geoPick').nth(2).click()
    page.locator('#geoDetail .geoSource button').first.click();click('Map report')
    click('Show full register');click('Reset map')
    for mode in ['Person matches','Journey matches']:
        click(mode);print(mode,stats(),flush=True)
        page.locator('#includeSecondary').check()
        print(stats(),flush=True);page.locator('.geoUnit>button').first.click()
        click('Investigation map');click('Reset map')
    click('Recruitment');print(stats(),flush=True)
    assert '8 reports' in stats()
    page.locator('#includeDemo').uncheck()
    assert '0 reports' in stats()
    page.locator('#includeDemo').check()
    page.locator('#map_area').select_option(label='Pune')
    assert '3 reports' in stats()
    page.locator('#map_filter').select_option('trail')
    page.locator('#geoDetail').get_by_text('Agency evidence',exact=False).first.click()
    click('Map evidence');print(stats(),flush=True)
    click('Reset map');page.locator('#map_month').select_option(index=1)
    click('Reset map');click('Reports');print(stats(),flush=True)
    page.set_viewport_size(dict(width=390,height=844))
    shot('map-mobile')
    assert page.evaluate('document.documentElement.scrollWidth<=390')
    assert not errors
    print('PASS',flush=True)
    page.close()
 browser.close()
