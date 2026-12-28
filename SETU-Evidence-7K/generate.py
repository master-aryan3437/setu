"""Rebuild SETU-Evidence-7K with Python 3.14. No network, packages or GPU needed."""
from pathlib import Path
from collections import Counter
import hashlib, json, random, re, unicodedata, csv
ROOT=Path(__file__).resolve().parent
DATA=ROOT/'data'
SEED=30122026
LANG=['en','mr','hi','mr-Latn','hi-Latn','mr-en','hi-en']
SPLITS=['train','validation','test']

def read_bank(file):
    groups={}
    for line in (ROOT/file).read_text(encoding="utf8").splitlines():
        if line.startswith('# '):
            name=line[2:]
            groups[name]=[]
        elif line.strip():
            cols=line.split('|')
            assert len(cols)==5 and all(cols),line
            groups[name].append(cols)
    return groups
BANK=read_bank("phrases.txt")
LABELS=list(BANK)
CTX=read_bank("contexts.txt")
assert len(LABELS)==12 and all(len(v)==10 for v in BANK.values())
assert len(CTX['neutral'])==30 and len(CTX['questions'])==12
def row(s):
    return s.split('|')
# Only the lead-in switches language. The quoted claim stays in its source script.
FIRST=list(map(row,[
'My statement|माझं निवेदन|मेरा बयान|Maza nivedan|Mera bayan',
'This is what happened to me|माझ्याबाबत असं घडलं|मेरे साथ ये हुआ|Mazyababat asa ghadla|Mere saath ye hua',
'I want to put this on record|मला ही बाब नोंदवायची आहे|मैं यह बात दर्ज कराना चाहता हूँ|Mala hi bab nondvaychi aahe|Main ye baat darj karana chahta hoon',
'My reply during the inquiry|चौकशीत माझं उत्तर|पूछताछ में मेरा जवाब|Chaukashit maza uttar|Poochtaach mein mera jawab',
'I wrote this in my message|माझ्या संदेशात मी असं लिहिलं|मैंने अपने संदेश में लिखा|Mazya sandeshat mi asa lihila|Maine apne sandesh mein likha',
'My account in my own words|माझ्या शब्दांत माझं म्हणणं|अपने शब्दों में मेरी बात|Mazya shabdat maza mhanana|Apne shabdon mein meri baat',
'I told the officer|मी अधिकाऱ्यांना सांगितलं|मैंने अधिकारी को बताया|Mi adhikaryanna sangitla|Maine adhikari ko bataya',
'My written response|माझं लेखी उत्तर|मेरा लिखित जवाब|Maza lekhi uttar|Mera likhit jawab']))
SECOND=list(map(row,[
'A worker told me|एका कामगाराने मला सांगितलं|एक मजदूर ने मुझसे कहा|Eka kamgarane mala sangitla|Ek mazdoor ne mujhse kaha',
'My brother sent this message|माझ्या भावाने हा संदेश पाठवला|मेरे भाई ने यह संदेश भेजा|Mazya bhavane ha sandesh pathavla|Mere bhai ne ye sandesh bheja',
'My colleague told me privately|माझ्या सहकाऱ्याने मला एकांतात सांगितलं|मेरे साथी ने मुझसे अकेले में कहा|Mazya sahakaryane mala ekantat sangitla|Mere sathi ne mujhse akele mein kaha',
'My relative said on the phone|माझ्या नातेवाइकाने फोनवर सांगितलं|मेरे रिश्तेदार ने फोन पर कहा|Mazya natevaikane phonevar sangitla|Mere rishtedar ne phone par kaha',
'A friend gave me this account|एका मित्राने मला असं सांगितलं|एक दोस्त ने मुझे यह बताया|Eka mitrane mala asa sangitla|Ek dost ne mujhe ye bataya',
'The caller told me|फोन करणाऱ्या व्यक्तीने मला सांगितलं|फोन करने वाले ने मुझे बताया|Phone karnarya vyaktine mala sangitla|Phone karne wale ne mujhe bataya']))
UNC=list(map(row,[
'I cannot confirm this account from a worker|कामगाराच्या या म्हणण्याची मला खात्री नाही|मजदूर की इस बात की मुझे पुष्टि नहीं है|Kamgarachya ya mhananyachi mala khatri nahi|Mazdoor ki is baat ki mujhe pushti nahi hai',
'I am unsure whether this message from a relative is accurate|नातेवाइकाच्या या संदेशात किती तथ्य आहे हे मला माहीत नाही|रिश्तेदार का यह संदेश कितना सही है मुझे पता नहीं|Natevaikachya ya sandeshat kiti tathya aahe he mala mahit nahi|Rishtedar ka ye sandesh kitna sahi hai mujhe pata nahi',
'This statement was forwarded to me and I am unsure if it is true|हे निवेदन मला दुसऱ्याकडून मिळालं, ते खरं आहे की नाही याची मला खात्री नाही|यह बयान मुझे किसी ने भेजा है, पता नहीं यह सच है या नहीं|He nivedan mala dusryakadun milala, te khara aahe ki nahi yachi mala khatri nahi|Ye bayan mujhe kisi ne bheja hai pata nahi ye sach hai ya nahi']))
ASK=list(map(row,[
'I have one question|माझा एक प्रश्न आहे|मेरा एक सवाल है|Maza ek prashna aahe|Mera ek sawal hai',
'I want to know|मला हे जाणून घ्यायचं आहे|मुझे यह जानना है|Mala he janun ghyaycha aahe|Mujhe ye jaanna hai',
'My question for the inquiry|चौकशीसाठी माझा प्रश्न|जाँच के लिए मेरा सवाल|Chaukashisathi maza prashna|Jaanch ke liye mera sawal']))
# Contextual material is independent of the evidence label.
SCENE=list(map(row,[
'The shift had just ended.|नुकतीच पाळी संपली होती.|अभी पाली खत्म हुई थी।|Nuktich pali sampli hoti.|Abhi pali khatam hui thi.',
'This came up when we talked about the new job.|नवीन कामाबद्दल बोलताना हा विषय निघाला.|नई नौकरी की बातचीत में यह बात सामने आई।|Navin kamabaddal boltana ha vishay nighala.|Nayi naukri ki baat mein ye baat saamne aayi.',
'The group had travelled together.|गटाने एकत्र प्रवास केला होता.|समूह ने साथ सफर किया था।|Gatane ekatra pravas kela hota.|Samooh ne saath safar kiya tha.',
'The work was seasonal.|काम हंगामी होतं.|काम मौसमी था।|Kaam hangami hota.|Kaam mausami tha.',
'This concerns the first week at work.|ही बाब कामाच्या पहिल्या आठवड्यातली आहे.|यह काम के पहले हफ्ते की बात है।|Hi bab kamachya pahilya athavdyatli aahe.|Ye kaam ke pehle hafte ki baat hai.',
'The date may be off by a day.|तारीख एक दिवस मागेपुढे असू शकते.|तारीख में एक दिन का फर्क हो सकता है।|Tarikh ek divas magepudhe asu shakte.|Tareekh mein ek din ka fark ho sakta hai.',
'We had spoken once before.|आधी एकदा बोलणं झालं होतं.|पहले एक बार बात हुई थी।|Aadhi ekda bolna zala hota.|Pehle ek baar baat hui thi.',
'The work started after the rains.|पावसाळ्यानंतर काम सुरू झालं.|बारिश के बाद काम शुरू हुआ।|Pavsalyanantar kaam suru zala.|Baarish ke baad kaam shuru hua.',
'There was a meeting at the bus stop.|बस थांब्यावर भेट झाली होती.|बस स्टॉप पर मुलाकात हुई थी।|Bus thambyavar bhet zali hoti.|Bus stop par mulakat hui thi.',
'This concerns a group of farm workers.|हे शेतमजुरांच्या एका गटाबद्दल आहे.|यह खेत मजदूरों के एक समूह की बात है।|He shetmajuranchya eka gatabaddal aahe.|Ye khet mazdooron ke ek samooh ki baat hai.',
'The team had started a new assignment.|पथकाने नवीन काम सुरू केलं होतं.|दल ने नया काम शुरू किया था।|Pathakane navin kaam suru kela hota.|Dal ne naya kaam shuru kiya tha.',
'We were discussing the journey back.|परतीच्या प्रवासाबद्दल चर्चा सुरू होती.|वापसी के सफर पर चर्चा चल रही थी।|Partichya pravasabaddal charcha suru hoti.|Wapasi ke safar par charcha chal rahi thi.',
'The exact address is unclear.|नेमका पत्ता स्पष्ट नाही.|सही पता स्पष्ट नहीं है।|Nemka patta spashta nahi.|Sahi pata spasht nahi hai.',
'This was recorded during a follow-up call.|पुन्हा फोन केला तेव्हा ही नोंद घेतली.|दोबारा फोन पर बात हुई तो यह दर्ज किया गया।|Punha phone kela tevha hi nond ghetli.|Dobara phone par baat hui to ye darj kiya gaya.',
'The matter came up during a family discussion.|घरच्या चर्चेत हा विषय निघाला.|घर की बातचीत में यह बात उठी।|Gharchya charchet ha vishay nighala.|Ghar ki baatcheet mein ye baat uthi.',
'The conversation was in the evening.|संध्याकाळी बोलणं झालं.|शाम को बातचीत हुई।|Sandhyakali bolna zala.|Shaam ko baatcheet hui.']))
def canon(text):
    return ''.join(c for c in unicodedata.normalize('NFC',text).casefold() if unicodedata.category(c)[0] in 'LNM')
VAR=[[] for _ in LANG]
for entry in (ROOT/'variants.txt').read_text(encoding='utf8').splitlines():
    if entry.startswith('#') or not entry:continue
    lang,x,y=entry.split('|')
    VAR[LANG.index(lang)].append((x,y))
def vary(t,col,r):
    options=[(x,y) for x,y in VAR[col] if x in t]
    if options and r.random()<.62:
        x,y=r.choice(options)
        t=t.replace(x,y,1)
    return t

def create():
    rng=random.Random(SEED)
    seen=set()
    docs=[]
    i=0
    for part,blocks in enumerate([14,3,3]):
        # Each block consists of 100 families and 350 surface forms.
        # Two independent random streams are unnecessary since all labels are preallocated.
        positive=[[0,1,2],[3,6],[4,8]][part]
        negative=[5,7,9][part]
        neutral=[range(18),range(18,24),range(24,30)][part]
        questions=[range(6),range(6,9),range(9,12)][part]
        queues={}
        def pick(key,options):
            if not queues.get(key):
                queues[key]=list(options)
                rng.shuffle(queues[key])
            return queues[key].pop()
        for block in range(blocks):
            modes=['background']*20+['single']*30+['multiple']*16+['counter']*12+['mixed_assertion']*10+['uncertain']*6+['question']*6
            rng.shuffle(modes)
            extra=[None]*50+['mr-Latn']*15+['hi-Latn']*10+['mr-en']*15+['hi-en']*10
            rng.shuffle(extra)
            for mode,fourth in zip(modes,extra):
                i+=1
                family=f'S{i:04}'
                variants=LANG[:3]+([fourth] if fourth else [])
                facts=[]
                def put(k,form,assertion):
                    facts.append((k,form,assertion))
                if mode=='background':
                    put('NONE',pick('bg',neutral),'BACKGROUND')
                elif mode=='question':
                    put(LABELS[pick('q',questions)],-1,'QUESTION')
                else:
                    key=pick(mode,LABELS if mode!='uncertain' else LABELS[:-1])
                    if mode=='counter':
                        put(key,negative,'NEGATED')
                    else:
                        put(key,pick(key,positive),'UNCERTAIN' if mode=='uncertain' else 'AFFIRMED')
                    if mode in ['multiple','mixed_assertion']:
                        # Do not pair a broad denial with a more specific example of the same conduct.
                        incompatible=[{'DEBT_COERCION','FORCED_WORK','MOVEMENT_RESTRICTION'},
                                      {'ISOLATION','COMMUNICATION_RESTRICTION'},
                                      {'DECEPTION','WAGE_WITHHOLDING'}]
                        choices=[v for v in LABELS if v!=key and not any({v,key}<=group for group in incompatible)]
                        other=rng.choice(choices)
                        if mode=='multiple':
                            put(other,pick(other,positive),'AFFIRMED')
                        else:
                            put(other,negative,'NEGATED')
                        rng.shuffle(facts)
                for attempt in range(500):
                    role=('SECOND_HAND' if mode=='uncertain' else 'QUESTIONER' if mode=='question' else rng.choice(['FIRST_PERSON','SECOND_HAND']))
                    lead=rng.choice(UNC if mode=='uncertain' else ASK if mode=='question' else FIRST if role=='FIRST_PERSON' else SECOND)
                    intro=rng.choice(SCENE)
                    style=rng.randrange(6)
                    made=[]
                    for lang in variants:
                        col={'mr-en':1,'hi-en':2}.get(lang,LANG.index(lang))
                        mix=lang.endswith('-en')
                        # Switch on the context sentence or on the lead-in.
                        context=intro[0 if mix and i%2 else col]
                        attribution=lead[0 if mix and not i%2 else col]
                        pre=attribution+' — “'
                        post='”'
                        if role=='FIRST_PERSON' and style==0:
                            pre,post='',''
                            if mix:context=intro[0]
                        if style in [0,1]:
                            post+=' '+context
                        elif style!=2 or mix:
                            pre=context+' '+pre
                        txt=pre
                        spans=[]
                        for key,t,a in facts:
                            if len(spans):txt+=' '
                            phrase=(CTX['neutral'][t] if key=='NONE' else CTX['questions'][LABELS.index(key)] if t==-1 else BANK[key][t])[col]
                            phrase=vary(phrase,col,rng)
                            start=len(txt)
                            txt+=phrase
                            if key!='NONE':
                                spans.append(dict(label=key,assertion=a,start=start,end=len(txt),quote=phrase))
                                if key=='DEBT_COERCION' and a in ('AFFIRMED','UNCERTAIN'):
                                    spans.append(dict(label='FORCED_WORK',assertion=a,start=start,end=len(txt),quote=phrase))
                        txt+=post
                        scores=[int(any(c['label']==k and c['assertion']=='AFFIRMED' for c in spans)) for k in LABELS]
                        mask=[int(not any(c['label']==k and c['assertion'] in ('UNCERTAIN','QUESTION') for c in spans)) for k in LABELS]
                        made.append(dict(id=family+'-'+lang,family=family,split=SPLITS[part],lang=lang,text=txt,
                            labels=scores,loss_mask=mask,claims=spans,source=role,mode=mode,synthetic=True,
                            annotation='rule_generated_unreviewed',pattern_ids=[f'{k}.{t}' for k,t,a in facts]))
                    keys={canon(m['text']) for m in made}
                    if len(keys)==len(made) and not (keys & seen):
                        seen.update(keys)
                        docs.extend(made)
                        break
                else: raise ValueError((mode,facts))
    return docs

if __name__=='__main__':
    DATA.mkdir(exist_ok=True)
    docs=create()
    (DATA/'label_order.json').write_text(json.dumps(LABELS,indent=2)+'\n',encoding='utf8')
    for split in SPLITS:
        rows=[d for d in docs if d['split']==split]
        random.Random(SEED).shuffle(rows)
        with (DATA/f'{split}.jsonl').open('w',encoding='utf8',newline='\n') as f:
            for d in rows:f.write(json.dumps(d,ensure_ascii=False)+'\n')
        print(split,len(rows),Counter(r['lang'] for r in rows))

