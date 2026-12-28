"""Generate a one-page challenge validation record from the latest completed run."""
import sys,json,hashlib,statistics
from pathlib import Path
P=Path(__file__).resolve().parent;Q=P/'validation'
sys.path[:0]=[str(P.parent/'.setutest'),str(P/'vendor')]
from playwright.sync_api import sync_playwright
import pypdfium2 as pdf
def get(k):return json.loads((Q/(k+'.json')).read_text(encoding='utf8'))
run=get('run');live=get('live');assess=get('screening');roles=get('roles')['summary']
assert run['restart_verified'] and run['dashboard_sha256']==hashlib.sha256((P/'SETU.html').read_bytes()).hexdigest()
assert all(live['checks'].values()) and len(live['checks'])==50 and len(live['submissions'])==9
assert all(isinstance(x,(int,float)) for x in get('browser').values())
assert all((r['guarded']=='strong')==(r['expected']=='alert') for r in assess)
assert roles=={'correct':10,'false_links':0,'missed':8}
def ocr(k):
 d=get(k);return sum(r['total']-len(r['different_or_missing']) for r in d.values())
assert (ocr('scans-before'),ocr('scans'))==(34,37)
times=[r['seconds'] for r in live['submissions']]
mr=live['submissions'][3]['matches']
html="""<!doctype html><meta charset="utf-8"><style>
@page{size:A4;margin:0}*{box-sizing:border-box}
body{padding:12mm 15mm;margin:0;font:13.5px/1.43 "Segoe UI","Nirmala UI",sans-serif;color:#16324b}
header,footer,.row{display:flex;align-items:center;justify-content:space-between;gap:12px}
header{border-top:4px solid #158171;padding:10px 0 14px;letter-spacing:1.5px;font-size:11px}header b{font-size:17px}
main{background:#122f48;padding:16px 22px;color:white;border-radius:12px}
main b{color:#8de5d3;font-size:12px;letter-spacing:2px}h1{font-size:29px;margin:4px 0}
h2{font-size:18px;color:#105e5a;margin:18px 0 5px}
p{margin:4px 0 10px} .row{margin:14px 0}
.row div{background:#eaf6f4;padding:12px 14px;flex:1;font-size:12px;border-radius:8px}
.row b{display:block;font-size:24px;color:#12645c}
table{border-collapse:collapse;width:100%;font-size:13px}td{padding:8px;border-bottom:1px solid #cddce3;vertical-align:top}td:first-child{width:25%;font-weight:650}
.note{border-left:4px solid #ce7630;background:#fff3e5;padding:11px 14px;margin:14px 0}
footer{border-top:1px solid #cddce3;padding:10px 0;font-size:11px;color:#4e6878}
</style>
<header><b>SETU</b><span>MAHARASHTRA &nbsp; / &nbsp; CHALLENGE REHEARSAL</span><span>SYNTHETIC ONLY</span></header>
<main><b>END-TO-END VALIDATION</b><h1>Investigation workflow test</h1>Marathi, Hindi and English · Local Windows laptop · Isolated register</main>
<div class="row"><div><b>50 / 50</b>Live workflow checks passed</div><div><b>9</b>Fictional submissions</div><div><b>490 / 490</b>Records restored on restart</div></div>
<h2>What the rehearsal demonstrated</h2>
<table><tr><td>Cross-district match</td><td>Pune and Nagpur reports named Asha Patil and आशा पाटील. SETU suggested the same person (PERSON_SCORE) and journey (JOURNEY_SCORE). These scores are uncalibrated.</td></tr>
<tr><td>Shared contractor</td><td>A separate Hindi report with the same recruiter produced no person or journey match and no new agency proposal.</td></tr>
<tr><td>Graph and evidence</td><td>The Pune follow-up returned one person and two journey suggestions. The Nanded report moved one agency pair into secondary review. Proposals rose from 21 to 22.</td></tr>
<tr><td>Review and export</td><td>Map filters, case comparisons, saved notes, JSON and A4 PDFs worked. The default PDF excluded the private test note. Offline replay remained separate from live cases.</td></tr></table>
<h2>What changed after testing</h2>
<p>The graph now withholds mixed assertions for review. Of 15 short screening examples, six described exploitation and passed the strong screen. Nine voluntary, denied or uncertain accounts were held for wording review. One voluntary account still triggered raw model flags.</p>
<p>Import checks now separate signature blocks and prevent submission of a previous draft after switching files. Multilingual OCR recovered three additional name fields. Scans require a manual comparison before submission.</p>
<div class="note"><b>Where review remains essential</b><br>Forced OCR matched 37 of 41 reference fields across three clean PDFs. Four identifiers differed. On 35 previously used narratives, SETU proposed 10 of 18 expected recruiter links and no incorrect links. Eight links were missed.</div>
<h2>How to interpret the result</h2>
<p>The median time from submission to case display was MEDIAN seconds, excluding file reading, model startup and PDF creation. This is a functional rehearsal using fictional adults and reused test cases. It cannot establish field accuracy or operational readiness.</p>
<footer><span>SETU · Local validation record</span><span>Dashboard SHA-256 · DIGEST…</span><span>1 / 1</span></footer>"""
html=html.replace('PERSON_SCORE',str(mr['person'][0][2])).replace('JOURNEY_SCORE',str(mr['incident'][0][2])).replace('MEDIAN',str(statistics.median(times))).replace('DIGEST',run['dashboard_sha256'][:14])
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome',headless=True)
 p=b.new_page();p.set_content(html);p.emulate_media(media='print')
 path=Q/'SETU-Validation.pdf'
 p.pdf(path=str(path),format='A4',print_background=True,prefer_css_page_size=True)
 b.close()
doc=pdf.PdfDocument(path)
doc[0].render(scale=1.12).to_pil().save(Q/'validation.png')
print('Pages',len(doc),'median',statistics.median(times))
assert len(doc)==1

