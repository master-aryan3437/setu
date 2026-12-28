"""Conservative, source-linked extraction from a single fictional adult's report."""
import re,datetime,unicodedata
DIST=dict(zip('Pune Satara Sangli Kolhapur Solapur Nashik Nagpur Thane Jalgaon Ahilyanagar Dhule Beed Latur Nanded Raigad Wardha'.split(),
'पुणे सातारा सांगली कोल्हापूर सोलापूर नाशिक नागपूर ठाणे जळगाव अहिल्यानगर धुळे बीड लातूर नांदेड रायगड वर्धा'.split()))
aliases={x.casefold():k for k,v in DIST.items() for x in [k,v]}
aliases.update({'पुणे':'Pune','पुणा':'Pune','पुने':'Pune','सतारा':'Satara','नागपुर':'Nagpur','कोल्हापुर':'Kolhapur','अहमदनगर':'Ahilyanagar','ahmednagar':'Ahilyanagar','सोलापुर':'Solapur','नासिक':'Nashik','थाणे':'Thane','रायगढ़':'Raigad','जलगांव':'Jalgaon','धुले':'Dhule','नांदेड़':'Nanded'})
labels={
'district':'reporting district|police district|district of registration|district|नोंदणी जिल्हा|पोलीस जिल्हा|जिल्हा|रिपोर्ट का जिला|जिला|ज़िला',
'name':'missing person name|name of missing person|missing person|victim name|name of victim|victim|worker name|बेपत्ता व्यक्तीचे नाव|हरवलेल्या व्यक्तीचे नाव|पीडितेचे नाव|पीडिताचे नाव|कामगाराचे नाव|लापता व्यक्ति का नाम|गुमशुदा का नाम|पीड़ित का नाम|पीड़िता का नाम',
'given':'given name|first name|पहिले नाव|पहला नाम',
'surname':'surname|last name|आडनाव|उपनाम',
'age':'age|victim age|वय|उम्र|आयु',
'home':'home district|native district|मूळ जिल्हा|राहण्याचा जिल्हा|गृह जिला|मूल जिला',
'relative':"relative|father|mother|father's name|mother's name|नातेवाईक|वडिलांचे नाव|आईचे नाव|पिता का नाम|माता का नाम|रिश्तेदार",
'contact':'household token|household id|कुटुंब संकेत|परिवार कोड',
'mark':'identification mark|distinguishing mark|ओळख खूण|ओळखीची खूण|पहचान चिह्न|पहचान का निशान',
'date':'journey date|date of journey|travel date|departure date|प्रवासाची तारीख|प्रवास दिनांक|यात्रा की तारीख|यात्रा दिनांक',
'origin':'origin|from|departure district|प्रस्थान|कुठून|कहाँ से|प्रस्थान जिला',
'destination':'destination|to|destination district|गंतव्य|कुठे|गंतव्य जिला',
'agency':'agency|agency id|agency token|recruitment agency|एजन्सी|एजेंसी|संस्था',
'sector':'sector|work sector|कामाचे क्षेत्र|कार्य क्षेत्र|क्षेत्र',
'vehicle':'vehicle|vehicle number|vehicle no|vehicle token|वाहन|वाहन क्रमांक|वाहन संख्या|गाड़ी नंबर',
'worksite':'worksite|workplace|कामाचे ठिकाण|कार्यस्थल|काम की जगह',
'recruiter':'recruiter|contractor|कंत्राटदार|मुकादम|ठेकेदार|भर्तीकर्ता',
'pickup':'pickup|pickup point|pick-up point|प्रस्थान स्थळ|पिकअप|पिकअप स्थान',
'statement':'statement|victim statement|narrative|incident description|जबाब|हकीकत|घटनेचा तपशील|बयान|घटना विवरण|घटना का विवरण',
'skip':'complainant|complainant name|informant|accused|fir date|registration date|police station|तक्रारदार|आरोपी|फिर्यादी|शिकायतकर्ता|सूचनाकर्ता|अभियुक्त'}
def norm(t):
    return re.sub(r'[ \t]+',' ',unicodedata.normalize('NFC',t).translate(str.maketrans('०१२३४५६७८९','0123456789')).replace('\u200d','').replace('\u200c','')).strip()
lookup={norm(x).casefold():k for k,v in labels.items() for x in v.split('|')}
pat=re.compile(r'(?:^|[\s,;|])('+'|'.join(map(re.escape,sorted(lookup,key=len,reverse=True)))+r')\s*(?:[:：=]|[-–]\s+)\s*',re.I)
places='|'.join(map(re.escape,sorted(aliases,key=len,reverse=True)))
route=re.compile(r'(?<![\w])('+places+r')\s*(?:हून|वरून|पासून|येथून|से|ते|to|→|->)\s*('+places+r')(?:ला|कडे|पर्यंत)?(?=[\s.,।;]|$)',re.I)
dt=r'\d{1,4}[./-]\d{1,2}[./-]\d{1,4}'
def extract(text,lang='auto'):
    raw=text.strip()
    if not raw or len(raw)>60000:raise ValueError('Use a readable report of up to 60,000 characters.')
    lines=raw.splitlines()
    text=norm(raw)
    if lang=='auto':
        mr=sum(w in text for w in 'जिल्हा वय नाव जबाब कामाचे मला माझे माझ्या आहे होते नाही'.split())
        hi=sum(w in text for w in 'जिला उम्र नाम बयान मुझे मेरा मेरे है था नहीं'.split())
        lang=('mr' if mr>hi else 'hi') if max(mr,hi) else 'en'
    choices={}; warnings=[]; skipped=False; pending=None; continuation=False
    def put(k,v,line):
        v=norm(v).strip(' ,|;')
        if not v or v.casefold() in ['unknown','n/a','-','—','अज्ञात','माहित नाही','पता नहीं']:return
        if k=='name':
            names=v.split()
            if len(names)>3 or re.search(r'[/&,\d]|\b(?:and|आणि|और)\b',v):
                warnings.append('Ambiguous person name. Enter one person manually.');return
            put('given',names[0],line)
            if len(names)>1:put('surname',names[-1],line)
            if len(names)==3:warnings.append('Check the name split. The middle component was omitted.')
            return
        if k in ['district','home','origin','destination']:
            v=aliases.get(v.rstrip('.।').casefold())
            if not v:warnings.append(f'Line {line} · Check {k} against the 16 supported districts.');return
        if k=='age':
            n=re.fullmatch(r'(\d{1,3})(?:\s*(?:years?(?: old)?|yrs|वर्षे|वर्ष|साल))?[.।]?',v,re.I)
            if not n:warnings.append('Check the age manually.');return
            if int(n[1])<18:raise ValueError('This demonstration is restricted to fictional adults.')
            if int(n[1])>100:warnings.append('Check the age manually.');return
            v=str(int(n[1]))
        if k=='date':
            try:
                a,b,c=re.split('[./-]',v.strip('.।'))
                if len(c)==4:a,c=c,a
                if len(a)!=4:raise ValueError()
                v=datetime.date(int(a),int(b),int(c)).isoformat()
            except ValueError:warnings.append(f'Line {line} · Check the journey date.');return
        if len(v)>(1200 if k=='statement' else 75):
            warnings.append('Select a shorter '+k+' manually.');return
        choices.setdefault(k,{}).setdefault(v,line)
    for i,l in enumerate(lines,1):
        line=norm(l)
        if not line:continue
        # Administrative footers must not become part of a worker's statement.
        if re.match(r"^(?:signature(?:s)?|signed by|thumb impression|स्वाक्षरी|\u0938\u0939\u0940(?=\s*[:\uff1a-]|$)|हस्ताक्षर|अंगूठे का निशान)(?:\s|[:：\-]|$)",line,re.I):
            pending=None;continuation=False;skipped=True
            continue
        if re.fullmatch(r"(?:missing person|victim|worker|बेपत्ता व्यक्ती|पीडित व्यक्ती|लापता व्यक्ति|पीड़ित व्यक्ति)(?: details| particulars|चा तपशील| का विवरण)?\s*[:：]?",line,re.I):
            skipped=False;pending='name' if line.endswith((':',chr(65306))) else None;continuation=False
            continue
        if re.fullmatch(r"(?:complainant|accused|informant|तक्रारदार|आरोपी|शिकायतकर्ता|सूचनाकर्ता)(?: details| particulars|चा तपशील| का विवरण)?\s*[:：]?",line,re.I):
            skipped=True;pending=None;continuation=False
            continue
        tags=list(pat.finditer(line))
        if tags:
            pending=None;continuation=False
            for j,m in enumerate(tags):
                k=lookup[m[1].casefold()]
                val=line[m.end():tags[j+1].start() if j+1<len(tags) else None].strip(' ,;|')
                if k=='skip':skipped=True;continue
                if skipped and k in ('age','home','relative','given','surname','mark','contact'):continue
                skipped=False
                if not val:pending=k
                else:put(k,val,i)
                continuation=k=='statement'
        elif pending:
            put(pending,line,i);pending=None
        elif continuation and re.match(r'^[^:]{1,40}:',line):
            continuation=False
        elif continuation and choices.get('statement'):
            d=choices['statement']
            if len(d)==1:
                v,n=d.popitem();put('statement',v+' '+line,n)
        elif re.match(r'^(complainant|accused|तक्रारदार|आरोपी|शिकायतकर्ता)',line,re.I):continue
        if not tags and re.match(r'^(missing person|victim|worker|बेपत्ता व्यक्ती|कामगार|लापता व्यक्ति|पीड़ित)\s',line,re.I):
            skipped=False
        if skipped:continue
        for m in route.finditer(line):
            put('origin',m[1],i);put('destination',m[2],i)
        for m in re.finditer(r'(?:travelled on|traveled on|departed on|journey on|दिनांक|दिनांक को)\s+('+dt+')',line,re.I):
            if re.search('travel|depart|journey|प्रवास|यात्रा|निघाल|गया|गई',line,re.I):put('date',m[1],i)
        if not tags:
            m=re.search(r'(?:missing person|victim|worker|बेपत्ता व्यक्ती|कामगार|लापता व्यक्ति|पीड़ित)\s+([^\s,।]+ [^\s,।]+),?\s+\(?(?:aged?|वय|उम्र|आयु)\s*(\d{1,3})',line,re.I)
            if m:put('name',m[1],i);put('age',m[2],i)
            for m in re.finditer(r'(?:reported in|report filed in|नोंदणी येथे|रिपोर्ट दर्ज हुई)\s+('+places+r')(?=[\s.,।]|$)',line,re.I):put('district',m[1],i)
            for m in re.finditer(r'(?:vehicle(?: number)?|registration no\.?|वाहन क्रमांक|वाहन संख्या|गाड़ी नंबर)\s+(MH[ -]?\d{2}[ -]?[A-Z]{1,3}[ -]?\d{4})(?!\w)',line,re.I):put('vehicle',m[1],i)
            for m in re.finditer(r'(?<![\w-])(AG|recruiter|vehicle|pickup|worksite|HOUSE)-[a-z0-9]{6,20}(?![\w-])',line,re.I):
                key=m[1].lower()
                put({'ag':'agency','house':'contact'}.get(key,key),m[0],i)
            quote=re.search(r'(?:victim stated|worker said|पीडिताने सांगितले|कामगार म्हणाला|पीड़ित ने कहा|श्रमिक ने बताया)[ ,]*[“"]([^”"]+)[”"]',line,re.I)
            if quote:put('statement',quote[1],i)
    conflicts=[k for k,v in choices.items() if len(v)>1]
    if conflicts:warnings.append('Conflicting values left blank for '+', '.join(conflicts)+'.')
    if any(k in conflicts for k in ['given','surname','age']):
        raise ValueError('Multiple or conflicting identities. Use a single-person excerpt.')
    fields={k:next(iter(v)) for k,v in choices.items() if len(v)==1}
    sources={k:choices[k][v] for k,v in fields.items()}
    if 'statement' not in fields:warnings.append('Select and copy the relevant statement from the source before analysis.')
    if not fields:warnings.append('No reliable fields detected. Check the language, layout and text quality.')
    return dict(fields=fields,sources=sources,language=lang,text=raw,warnings=list(dict.fromkeys(warnings))[:15])

