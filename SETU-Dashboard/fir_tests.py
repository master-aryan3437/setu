from document import *
from docx import Document
from fir import extract
out=P/'FIR-samples'
out.mkdir(exist_ok=True)
samples={'en':"""SETU   /   FICTIONAL ADULT REPORT   /   TRAINING ONLY
Reporting district: Pune
Complainant: Sample Informant
FIR date: 26/05/2026
Missing person: सचिन गायकवाड
Age: 47
Relative: राजेश
Journey date: 13/05/2026
From: Satara
To: Nagpur
Agency: AG-0ECD263F028
Sector: warehousing
Recruiter: recruiter-5877AEF8A9D
Worksite: worksite-CE519B0AC77
Pickup: pickup-224EDE13D95
Vehicle: vehicle-9E0865DFE78
Statement: They forced me to keep working to clear the advance.""",
'mr':"""SETU   /   काल्पनिक प्रशिक्षण नमुना
जिल्हा: नांदेड
तक्रारदार: नमुना व्यक्ती
बेपत्ता व्यक्तीचे नाव: डेमो सेन
वय: ३३
मूळ जिल्हा: सातारा
नातेवाईक: विजया
प्रवास दिनांक: १८/०६/२०२६
अहिल्यानगर येथून नांदेड
एजन्सी: AG-97C25BE6581
मुकादम: recruiter-39AC13EFB45
वाहन: vehicle-DEMO-ONE
कामाचे ठिकाण: worksite-97B2F3DFB92
जबाब: उचल फेडण्यासाठी माझ्याकडून जबरदस्तीने काम करून घेतलं.""",
'hi':"""SETU   /   काल्पनिक प्रशिक्षण उदाहरण
जिला: पुणे
शिकायतकर्ता: उदाहरण व्यक्ति
लापता व्यक्ति का नाम: नमूना सेन
उम्र: २९ वर्ष
मूल जिला: सतारा
पिता का नाम: उदाहरण
यात्रा की तारीख: ०५/०७/२०२६
सतारा से नागपुर
वाहन: DEMO-07
ठेकेदार: DEMO-TWO
बयान: मैंने अपनी इच्छा से काम किया। पूरा वेतन समय पर मिला।"""}
if __name__=='__main__':
 for lang,t in samples.items():
    (out/(lang+'.txt')).write_text(t,encoding='utf8')
    d=Document()
    for l in t.splitlines():d.add_paragraph(l)
    b=io.BytesIO();d.save(b)
    r=decode(b.getvalue(),'docx','auto')
    assert r['fields']==extract(t)['fields']
    print(lang,r['language'],r['fields'])
    if lang=='hi':(out/'hi.docx').write_bytes(b.getvalue())
 assert extract('District: Pune\nDistrict: Thane\nFIR date: 08/05/2026\nComplainant: Dummy Person')['fields']=={}
 assert extract('Victim Demo Sen, aged 30 travelled on 04/03/2026 from Satara to Pune.')['fields']==dict(given='Demo',surname='Sen',age='30',date='2026-03-04',origin='Satara',destination='Pune')
 for line in ['कामगार डेमो सेन, वय ३० दिनांक ०४/०३/२०२६ रोजी सातारा येथून पुणे येथे प्रवास केला.', 'लापता व्यक्ति डेमो सेन, उम्र ३० दिनांक ०४/०३/२०२६ सतारा से पुणे गया।']:
    assert extract(line)['fields']==dict(given='डेमो',surname='सेन',age='30',date='2026-03-04',origin='Satara',destination='Pune')
 assert extract('Report filed in Pune. Worker said “The wages were paid.”')['fields']==dict(district='Pune',statement='The wages were paid.')
 for t in ['Age: 16','Missing person: Sample One\nMissing person: Sample Two']:
    try:extract(t)
    except ValueError:continue
    raise AssertionError(t)

