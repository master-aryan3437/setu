"""V0.3 uses the V0.2 XLM-R model and a separate local span classifier."""
from fir3_train import *
from fir_live import model as old
from functools import lru_cache
@lru_cache(maxsize=1)
def classifier():
    m=net(2304,len(roles))
    m.load_state_dict(torch.load(D/'span.pt',weights_only=True))
    return m.eval()
def rx(s):return re.compile(s,re.I)
blocked=rx(r"\b(?:not|never|no|denie\w*|didn.t|isn.t|wasn.t|may|might|maybe|possibly|possible|allegedly|unclear|unconfirmed|unsure|rumou?r\w*|suspect\w*|whether|perhaps|unknown|ruled out|cannot|could|uncertain|doubt\w*|if|nahi\w*|nah[iy]|nai|nahin|navh\w*|nako|mat|kadachit|shayad|shaayad|shak|inkar|pata nahi|sambhav|afwah|pushti|khatri)\b|[?]|नाही|नव्ह|नाहीत|नकार|नहीं|नही|नकारा|इनकार|इन्कार|नसल्य|अनिश्चित|अफवा|अफवाह|अपुष्ट|कदाचित|शायद|संभव|अस्पष्ट|शंका|संशय|पुष्टि|खात्री|अज्ञात|माहित नाही|पडताळणी|संदेह|हो सकता|बताया जाता")
witness=rx(r'witness|driver|bystander|sakshi|gawa+h|cha+lak|साक्ष|गवाह|चालक')
caller=rx(r'\b(?:police|complain\w*|informant|report(?:ed)?|statement|firyadi|takrar|shikayat\w*|baya+n|jaba+b)\b|तक्रार|फिर्यादी|जबाब|पोलीस|शिकायत|थाने|पुलिस|बयान|सूचना')
sub=rx(r'\b(?:age[d]?|years? old|missing|victim|bepatta|lapata|gumshuda|harav\w*|vay|umar|umra|talash|shodh)\b|वय|वर्षां|वर्षाच|शोध|हरव|बेपत्ता|लापता|तलाश|उम्र|आयु|गुमशुदा|ढूंढ|साल का|पीड़ित')
hire=rx(r'\b(?:recruit\w*|hir(?:e|ed|ing|es)|contractor|job[s]?|employ\w*|arranged (?:the )?work|offered (?:them )?work|muka+da+m|kantratdar|theke?da+r|bharti|n[ao]u?k[ar]+i|ka+ma?var|ka+m (?:par|d\w+|mil\w+))\b|मुकादम|कंत्राटदार|कामावर|काम मिळ|काम दिल|काम दे|कामाची व्यवस्था|नोकरी|ठेकेदार|भर्ती|भरती|नौकरी|काम (?:पर|दिल|दिय|दे|का इंत|मिल)')
def denied(s):
    return blocked.search(s.replace('जानकारी','')) or re.search(r"\b(?:couldn't|hardly|unlikely|allegation|mistook|unverified|unrelated|nah|na|invalid|unsubstantiated|disputed|untrue|mistake|guess|probably|seems|seemed|wrongly)\b|पुष्टी|चुकी|शक्यता|ऐकीव|नसून|खोटी|खोटे|माहीत नाही|अफवाह|सिर्फ|बिना|कोई संबंध|गलत|सूत्रों",s,re.I)
def sentences(t):
    for m in re.finditer(r'[^.।!?\n;]+[.।!?;]?',t):
        s=m[0].strip()
        if words(s):yield m.start()+len(m[0])-len(m[0].lstrip()),s
def chunks(enc,t):
    """Split oversized inputs on sentence boundaries. Preserve absolute offsets."""
    if len(t)>60000:raise ValueError('Use a shorter text.')
    spans=words(t)
    if not spans:raise ValueError('No readable words.')
    sizes=[max(1,len(v.ids)-2) for v in enc.tok.encode_batch([t[a:b] for a,b in spans])]
    if sum(sizes)>9000:raise ValueError('Use an excerpt below 9,000 word pieces.')
    start=0
    while start<len(spans):
        end=start;total=0;last=None
        while end<len(spans) and total+sizes[end]<=510:
            total+=sizes[end];end+=1
            if end<len(spans) and re.search(r'[.।!?\n;]',t[spans[end-1][1]:spans[end][0]]):last=end
        if end==start:raise ValueError('A token is too long. Check OCR.')
        if end<len(spans) and last:end=last
        a=spans[start][0] if start else 0;b=spans[end][0] if end<len(spans) else len(t)
        yield a,t[a:b]
        start=end
def vectors(enc,texts):
    unique=list(dict.fromkeys(texts));unique.sort(key=lambda t:len(words(t)))
    z={}
    for j in range(0,len(unique),8):
        batch=unique[j:j+8]
        z.update(zip(batch,encode(enc,batch)))
    return z
def needed(enc,t):
    for _,part in chunks(enc,t):
        yield part
        for _,s in sentences(part):
            if len(words(s))>=2 and (hire.search(s) or sub.search(s) or caller.search(s) or witness.search(s)):yield s
stops=set('vay umar umra ayu age aged years old the worker person victim missing recruiter driver witness informant his her for job work by was who said filed from in male female mukadam thekedar contractor kamgar mazdoor lapata bepatta vyakti gumshuda yanni yancha yane ne ko ki ka ha hai aahe par nav naam naukri nakri kaam kam kela गुमशुदा वय उम्र वयाचे आयु कामगार द्वारा लापता व्यक्ती मुकादम चालक यांचे यांनी ने का को जबाब नाम भरती काम ठेकेदार कंत्राटदार'.split())
def safe_name(name):
    return len(name.split())==2 and not re.search(r'[\d_@#/|]',name) and all(len(w)>1 and w.casefold() not in aliases and w.casefold() not in stops for w in name.split())
roman=rx(r'\b(?:vay|bepatta|kamgar|bharti|mukadam|yanni|yane|kaam|umar|umra|naukri|thekedar|lapata|mazdoor|kamavar|gumshuda|kaamavar)\b')
def label(s):
    if witness.search(s):return 'witness'
    if sub.search(s):return 'subject'
    if caller.search(s):return 'informant'
    if hire.search(s):return 'excluded' if denied(s) else 'recruiter'
    return None
@torch.no_grad()
def infer(enc,t,z=None):
    if z is None:z=vectors(enc,needed(enc,t))
    ents=[];base_edges=[];notes=[];unclear=False
    def note(s):
        if s not in notes:notes.append(s)
    parts=list(chunks(enc,t))
    for off,part in parts:
        raw,edges=old.predict(part,z[part],.4)
        if len(parts)==1:baseline=(raw,edges)
        else:baseline=None
        for e in raw:
            if e['kind']!='person' and value(e['role'],e['value']):
                ents.append(dict(e,start=off+e['start'],end=off+e['end'],line=e['line']+t[:off].count('\n')))
        for edge in edges:
            if edge['role']=='recruiter':continue
            a=raw[edge['source']];b=raw[edge['target']]
            base_edges.append((off+a['start'],a['value'],off+b['start'],edge))
        for pos,s in sentences(part):
            w=words(s);role=label(s)
            if not role or len(w)<2:continue
            local=[e for e in raw if e['kind']=='person' and pos<=e['start']<pos+len(s)]
            dist=classifier()(features(z[s])).softmax(1)
            best=[]
            for idx,p in enumerate(dist):
                a,b=w[idx][0],w[idx+1][1];name=s[a:b]
                if not safe_name(name) or re.search(r'[,;:]',name):continue
                same=any(e['start']==pos+a and e['end']==pos+b for e in local)
                person=float(1-p[0])
                evidence=float(p[roles.index(role)])
                score=.50*person+.25*evidence+.25*same
                if (person>=.58 and score>=.40) or same:best.append((score,a,b,name))
            if roman.search(s):
                capital=[(a,d,s[a:d]) for (a,b),(c,d) in zip(w,w[1:]) if safe_name(s[a:d]) and re.fullmatch(r'[A-Z][a-z]+ [A-Z][a-z]+',s[a:d])]
                if len(capital)==1 and not denied(s):
                    a,b,name=capital[0]
                    best=[(.65,a,b,name)]
                elif len(capital)>1 and role in ('subject','recruiter'):unclear=True
            best.sort(reverse=True)
            if role=='excluded':note('A negated or uncertain recruitment mention was withheld.')
            if role=='recruiter' and re.search(r'\b(?:or|and|ya|aur|aani)\b| किंवा | और | आणि | या ',s,re.I):
                unclear=True;note('Check the recruitment clause for multiple parties.')
            if best and any(p>=.58 and (a>=best[0][2] or b<=best[0][1]) for p,a,b,_ in best[1:]):
                if role in ('subject','recruiter'):unclear=True
                note('Several possible names in one clause. Review manually.');continue
            if not best:
                if role in ('subject','recruiter'):note('Could not verify a complete name in a relevant sentence.')
                continue
            score,a,b,name=best[0]
            if role in ('subject','recruiter') and score<.4 and not any(e['value']==name and e['score']>=.75 for e in local):continue
            if role=='subject' and (denied(s) or caller.search(s) or re.search(r'\b(?:and|aur|aani)\b| आणि | और ',s,re.I)):
                unclear=True;note('Ambiguous subject or reporting role.');continue
            start=off+pos+a
            ents.append(dict(start=start,end=off+pos+b,value=name,role=role,kind='person',line=t[:start].count('\n')+1,score=round(score,4)))
    # Reject overlapping numeric or date spans inside a selected name.
    ents=[e for e in ents if e['kind']=='person' or not any(v['kind']=='person' and v['start']<e['end'] and e['start']<v['end'] for v in ents)]
    ents.sort(key=lambda e:e['start'])
    ids=lambda k:[i for i,e in enumerate(ents) if e['role']==k]
    subjects=ids('subject');recruiters=ids('recruiter');edges=[]
    if len(subjects)!=1 or unclear:
        note('One unambiguous subject is required. Review separate excerpts before linking.')
        return ents,[],{},notes,baseline
    i=subjects[0];u=ents[i]
    if len(recruiters)==1:
        j=recruiters[0];v=ents[j]
        other={e['value'].casefold() for n,e in enumerate(ents) if n!=j and e['kind']=='person'}
        if not any(a<=u['start']<a+len(s) and a<=v['start']<a+len(s) for a,s in parts):
            note('Names appear in separate model windows. Check the source before linking.')
        elif v['value'].casefold() not in other and not re.search(r'\b(?:correction|retract\w*|withdraw\w*|mistaken|unconfirmed|unverified|not confirmed|could not confirm)\b|दुरुस्ती|सुधार|चूक|पुष्टी नाही',t,re.I):
            edges.append(dict(source=i,target=j,role='recruiter',score=min(u['score'],v['score'])))
        else:note('Conflicting role or correction. Recruiter withheld.')
    elif recruiters:note('Competing recruiters. Verify manually.')
    for start,name,end,edge in base_edges:
        if start!=u['start'] or name!=u['value']:continue
        matches=ids(edge['role'])
        if len(matches)!=1:continue
        j=matches[0];e=ents[j]
        if e['start']!=end or not value(e['role'],e['value']):continue
        clause=next((s for a,s in sentences(t) if a<=end<a+len(s)),'')
        if denied(clause):continue
        if e['role']=='vehicle' and not re.fullmatch(r'MH\d{2}[A-Z]{1,3}\d{4}',norm(e['value'])):
            note('Vehicle format uncertain. Verify original characters.');continue
        edges.append(dict(edge,source=i,target=j))
    pred=project(ents,edges,0)
    for k in ('district',):
        if k in pred and ents[ids(k)[0]]['score']<.4:pred.pop(k)
    return ents,edges,pred,notes,baseline

