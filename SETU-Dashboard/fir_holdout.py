"""Final synthetic challenge set. Two new narrative forms per language, no training names."""
from fir_eval import *
from fir_corpus import DIST
import random
forms={
'en':[
'{caller} reported in {district} on {filed}.|Victim {subject}, aged {age}, was last living in {home}.|The group travelled on {date} from {origin} to {destination}.|{recruiter} found them a job at a factory.|They went in vehicle number {vehicle}.|{other} was interviewed as a witness.',
'A statement was recorded at {district} on {filed} from {caller}.|The family is looking for {subject} of {home}, now {age} years old.|On {date}, the group boarded a bus in {origin} bound for {destination}.|They say {recruiter} hired the group.|The ticket shows bus number {vehicle}.|{other} denied employing anyone.'],
'mr':[
'{caller} यांनी {district} येथे {filed} रोजी फिर्याद नोंदवली.|बेपत्ता व्यक्ती {subject}, वय {age}, सध्या {home} येथे राहते.|दिनांक {date} रोजी {origin} येथून {destination} येथे प्रवास केला.|मुकादम म्हणून {recruiter} यांचे नाव सांगितले.|गटाचे वाहन क्रमांक {vehicle} असे होते.|{other} यांनी फक्त साक्ष दिली.',
'{filed} या दिवशी {district} येथे जबाब देणारे {caller} होते.|{home} येथील {subject} या {age} वर्षांच्या तरुणाचा शोध चालू आहे.|{origin} येथे बस पकडून ते {date} रोजी {destination} येथे उतरले.|कारखान्यात काम मिळवून देणारे {recruiter} होते.|बसवर {vehicle} हा नंबर दिसला.|{other} यांच्याकडे चौकशी झाली पण ते काम देत नव्हते.'],
'hi':[
'{district} में {filed} को {caller} ने शिकायत दर्ज कराई।|लापता व्यक्ति {subject}, उम्र {age}, का मूल गांव {home} है।|दिनांक {date} को दल {origin} से {destination} गया।|ठेकेदार के रूप में {recruiter} का नाम लिया गया।|उनके वाहन संख्या {vehicle} की जानकारी मिली।|{other} को गवाह के तौर पर बुलाया गया।',
'{caller} का बयान {filed} को {district} में लिया गया।|परिवार {home} के रहने वाले {subject} को ढूंढ रहा है जिनकी आयु {age} वर्ष है।|दल ने {date} को {origin} में बस पकड़ी और {destination} पहुंचा।|काम पर रखने वाले व्यक्ति को {recruiter} बताया गया।|टिकट पर बस का नंबर {vehicle} था।|{other} ने काम देने से इनकार किया।']}
def cases():
    rng=random.Random(19447)
    rows=[]
    for lang,options in forms.items():
        names=('Harish Arjun Aditya Dinesh Vijay Nilesh' if lang=='en' else 'हरीश अर्जुन आदित्य दिनेश विजय नीलेश').split()
        surnames=('Joshi Jadhav Shah More' if lang=='en' else 'जोशी जाधव शाह मोरे').split()
        for i in range(30):
            ns=[n+' '+rng.choice(surnames) for n in rng.sample(names,4)]
            places=rng.sample(list(DIST if lang=='en' else DIST.values()),4)
            v=dict(zip('caller subject recruiter other district home origin destination'.split(),ns+places))
            v.update(date=f'{rng.randint(1,24):02}-08-2026',filed=f'{rng.randint(1,24):02}-09-2026',vehicle=f'MH12XY{rng.randint(1000,9999)}',age=str(rng.randint(20,58)))
            clauses=[s for j,s in enumerate(options[i%2].split('|')) if j<2 or (i+j)%5]
            rng.shuffle(clauses)
            if i%3==0 and lang!='en':
                for k in ['date','filed','age']:v[k]=v[k].translate(str.maketrans('0123456789','०१२३४५६७८९'))
            text='';spans=[]
            for part in re.split(r'(\{\w+\})',' '.join(clauses)):
                if part.startswith('{'):
                    k=part[1:-1];part=v[k];spans.append([len(text),len(text)+len(part),k])
                text+=part
            rows.append(dict(text=text,lang=lang,spans=spans))
    return rows
if __name__=='__main__':
    docs=cases()
    (P/'holdout.json').write_text(json.dumps(docs,ensure_ascii=False,indent=1),encoding='utf8')
    enc=Frozen();z=[]
    for i in range(0,len(docs),10):z.extend(encode(enc,[d['text'] for d in docs[i:i+10]]))
    torch.set_num_threads(1)
    result=run(Heads(),list(zip(docs,z)),.4,True)
    (P/'holdout_metrics.json').write_text(json.dumps(result,indent=2))
    for k,v in result.items():print(k,v['tp'],v['fp'],v['fn'],v['precision'],v['recall'],v['f1'])
