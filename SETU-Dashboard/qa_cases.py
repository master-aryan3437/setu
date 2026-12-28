"""New fictional adult reports, plus control inputs for manual rehearsal."""
from pathlib import Path
from docx import Document
P=Path(__file__).parent
Q=P/'validation';C=Q/'FIRs'
C.mkdir(exist_ok=True,parents=True)
reports={
'en':"""SETU / SIMULATED REPORT / MH-QA-101
Reporting district: Pune
FIR date: 08/08/2026
Complainant: Sample Relative
Missing person details
First name: Asha
Surname: Patil
Age: 31
Relative: Sagar
Home district: Satara
Household token: HOUSE-QA77445
Journey date: 03/08/2026
From: Satara
To: Nagpur
Agency: AG-QA77445
Recruiter: recruiter-QA77445
Vehicle: MH12DE3412
Worksite: worksite-QA77445
Pickup: pickup-QA77445
Sector: warehousing
Statement: The supervisor kept my identity card and locked the exit. I was forced to work until I repaid the advance.
Signature of informant
Sample Relative""",
'mr':"""SETU / काल्पनिक प्रशिक्षण नमुना / MH-QA-102
जिल्हा: नागपूर
तक्रारदार: नमुना नातेवाईक
बेपत्ता व्यक्तीचे नाव: आशा पाटील
वय: ३१ वर्षे
नातेवाईक: सागर
मूळ जिल्हा: सातारा
कुटुंब संकेत: HOUSE-QA77445
प्रवास दिनांक: ०३/०८/२०२६
सातारा येथून नागपूर
एजन्सी: AG-QA77445
मुकादम: recruiter-QA77445
वाहन क्रमांक: MH12DE3412
कामाचे ठिकाण: worksite-QA77445
पिकअप: pickup-QA77445
क्षेत्र: warehousing
जबाब: पगार मागितल्यावर मुकादमाने मला मारहाण केली आणि बाहेर जाऊ दिले नाही.
स्वाक्षरी
नमुना व्यक्ती""",
'hi':"""SETU / काल्पनिक प्रशिक्षण उदाहरण / MH-QA-103
जिला: ठाणे
शिकायतकर्ता: नमूना व्यक्ति
लापता व्यक्ति का नाम: मीना जोशी
उम्र: ४४ वर्ष
पिता का नाम: विजय
मूल जिला: पुणे
परिवार कोड: HOUSE-QA98124
यात्रा की तारीख: १८/०९/२०२६
पुणे से ठाणे
एजेंसी: AG-QA88991
ठेकेदार: recruiter-QA77445
वाहन संख्या: MH04DE7890
कार्यस्थल: worksite-QA88991
बयान: मैं अपनी मर्जी से काम करने गया था। मुझे पूरा वेतन मिला और मैं घर लौट आया।
हस्ताक्षर
नमूना व्यक्ति"""}
if __name__=='__main__':
 from fir import extract
 for lang,t in reports.items():
    out=extract(t)
    print(lang,out['language'],out['fields'],out['warnings'])
    (C/(lang+'.txt')).write_text(t,encoding='utf8')
    if lang=='hi':
        d=Document()
        for l in t.splitlines():d.add_paragraph(l)
        d.save(C/'hi.docx')
