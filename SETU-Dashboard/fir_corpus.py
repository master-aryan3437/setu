"""Synthetic single-subject reports with roles and explicit link polarity."""
import re,random,json
from pathlib import Path
from fir import DIST
P=Path(__file__).resolve().parent/'fir_v2'
P.mkdir(exist_ok=True)
# Last two phrasing families are reserved for validation and test respectively.
patterns={
'en':[
'{caller} reported in {district} on {filed}.|Victim {subject}, aged {age}, lives in {home}.|The worker travelled on {date} from {origin} to {destination}.|Contractor {recruiter} arranged the job.|The vehicle was {vehicle}.|{other} did not recruit the worker.',
'On {filed}, {caller} filed a complaint in {district}.|The missing person is {subject}, age {age}, from {home}.|On {date} the worker left {origin} for {destination}.|The recruiter was {recruiter}.|They used vehicle number {vehicle}.|A different contractor, {other}, was not involved.',
'The informant, {caller}, approached police in {district} on {filed}.|The worker named {subject} is {age} years old and resides in {home}.|Departure from {origin} to {destination} took place on {date}.|Work was arranged by {recruiter}.|The bus bore registration {vehicle}.|{other} was mentioned only as a witness.',
'{district} police heard from {caller} on {filed}.|The missing worker {subject}, aged {age}, is a resident of {home}.|A trip to {destination} from {origin} began on {date}.|{recruiter} recruited the worker.|The van carried the plate {vehicle}.|The witness {other} had no role in hiring.',
'According to a report lodged by {caller} at {district} on {filed},|the person sought is {subject}, a resident of {home}, aged {age}.|The worker departed on {date} and went from {origin} to {destination}.|The person who offered the job was {recruiter}.|Transport was in a van numbered {vehicle}.|Police ruled out {other} as the recruiter.'],
'mr':[
'{caller} यांनी {filed} रोजी {district} येथे तक्रार दिली.|कामगार {subject}, वय {age}, मूळ गाव {home} आहे.|दिनांक {date} रोजी {origin} येथून {destination} येथे प्रवास झाला.|मुकादम {recruiter} यांनी काम दिले.|वाहन क्रमांक {vehicle} होता.|{other} यांनी भरती केली नाही.',
'{district} येथे {caller} यांनी {filed} रोजी नोंद केली.|बेपत्ता व्यक्ती {subject}, वय {age}, रा. {home} आहे.|{date} रोजी कामगार {origin} येथून {destination} कडे निघाला.|कंत्राटदाराचे नाव {recruiter} आहे.|गाडीचा नंबर {vehicle} आहे.|{other} यांचा सहभाग नव्हता.',
'{filed} रोजी फिर्यादी {caller} हे {district} पोलिसांकडे आले.|{subject} हा {age} वर्षांचा कामगार {home} येथे राहतो.|{origin} ते {destination} असा प्रवास {date} रोजी झाला.|कामाची व्यवस्था {recruiter} यांनी केली.|प्रवासासाठी {vehicle} हे वाहन वापरले.|{other} हे फक्त साक्षीदार होते.',
'{caller} यांची तक्रार {district} येथे {filed} रोजी आली.|हरवलेला कामगार {subject} हा {age} वर्षांचा असून {home} येथील आहे.|{date} ला {origin} पासून {destination} पर्यंत प्रवास केला.|{recruiter} यांनी कामावर घेतले.|बसचा क्रमांक {vehicle} असल्याचे समजले.|{other} यांचा भरतीशी संबंध नाही.',
'{filed} रोजी {district} पोलीस ठाण्यात {caller} यांनी माहिती दिली.|शोध सुरू असलेल्या व्यक्तीचे नाव {subject} असून वय {age} वर्षे व मूळ जिल्हा {home} आहे.|कामगार {date} रोजी {origin} येथून निघून {destination} येथे पोहोचला.|कामाचे आश्वासन देणारे मुकादम {recruiter} होते.|त्यांना नेणाऱ्या गाडीवर {vehicle} असा क्रमांक होता.|{other} यांनी केवळ साक्ष दिली.'],
'hi':[
'{caller} ने {filed} को {district} में शिकायत की।|लापता व्यक्ति {subject}, उम्र {age}, का घर {home} में है।|दिनांक {date} को मजदूर {origin} से {destination} गया।|ठेकेदार {recruiter} ने काम दिया।|वाहन संख्या {vehicle} थी।|{other} ने भर्ती नहीं की।',
'{district} में {caller} ने {filed} को रिपोर्ट दी।|पीड़ित {subject}, उम्र {age}, निवासी {home} है।|{date} को वह {origin} से {destination} के लिए निकला।|भर्ती करने वाला {recruiter} था।|गाड़ी का नंबर {vehicle} था।|{other} की कोई भूमिका नहीं थी।',
'{filed} को शिकायतकर्ता {caller} ने {district} पुलिस से संपर्क किया।|{subject} नाम का मजदूर {age} साल का है और {home} में रहता है।|{origin} से {destination} की यात्रा {date} को हुई।|काम का इंतजाम {recruiter} ने किया।|बस पर {vehicle} लिखा था।|{other} केवल गवाह था।',
'{caller} की शिकायत {filed} को {district} में दर्ज हुई।|गुमशुदा मजदूर {subject} की उम्र {age} वर्ष है और पता {home} है।|{date} को {origin} से चलकर वह {destination} पहुंचा।|{recruiter} ने नौकरी दिलाई।|वाहन का पंजीकरण {vehicle} था।|{other} का भर्ती से संबंध नहीं है।',
'{district} थाने में {filed} को सूचना देने वाले का नाम {caller} था।|जिस व्यक्ति की तलाश है वह {subject} है, उम्र {age} वर्ष, मूल निवासी {home}।|मजदूर {origin} से {destination} के लिए {date} को रवाना हुआ।|नौकरी का प्रस्ताव देने वाले ठेकेदार का नाम {recruiter} था।|यात्रा में इस्तेमाल हुई गाड़ी का नंबर {vehicle} बताया गया।|{other} ने सिर्फ गवाही दी।']}
def generate():
 rng=random.Random(382)
 for split,n,j in [('train',100,0),('dev',18,1),('test',30,2)]:
    rows=[]
    for lang,templates in patterns.items():
        pool=('Amit Rohan Vivek Ajay Sanjay Arun Deepak Milan Akash Nitin Rahul Hemant Sagar Raj Kiran Manoj Neel Pratik' if lang=='en' else 'अमित रोहन विवेक अजय संजय अरुण दीपक मिलन आकाश नितीन राहुल हेमंत सागर राज किरण मनोज नील प्रतीक').split()
        surn=('Sen Kale Patil More Desai Shah Pawar Shinde' if lang=='en' else 'सेन काळे पाटील मोरे देसाई शाह पवार शिंदे').split()
        for i in range(n):
            names=rng.sample([pool[k]+' '+s for k in (range(10) if not j else range(6+4*j,10+4*j)) for s in surn],4)
            loc=rng.sample(list(DIST if lang=='en' else DIST.values()),4)
            vals=dict(zip('caller subject recruiter other district home origin destination'.split(),names+loc))
            vals.update(age=str(rng.randrange(19,60)),date=f'{rng.randrange(1,29):02}/04/2026',filed=f'{rng.randrange(1,29):02}/05/2026',vehicle=f'MH{rng.randrange(10,49)}AB{rng.randrange(1000,9999)}')
            month=rng.randint(1,11)
            vals.update(date=f'{rng.randint(1,27):02}/{month:02}/2026',filed=f'{rng.randint(1,27):02}/{month+1:02}/2026')
            if rng.random()<.5 and lang!='en':vals={k:(v.translate(str.maketrans('0123456789','०१२३४५६७८९')) if k!='vehicle' else v) for k,v in vals.items()}
            clauses=[templates[rng.randrange(3) if not j else j+2].split('|')[k] for k in range(6) if k<2 or rng.random()<[1,1,.85,.72,.68,.58][k]]
            rng.shuffle(clauses)
            if lang=='en':clauses=[c.replace('on {filed},','on {filed}.').replace('the person sought','The person sought') for c in clauses]
            text='';spans=[]
            for p in re.split(r'(\{\w+\})',' '.join(clauses)):
                if p.startswith('{'):
                    k=p[1:-1];v=vals[k];spans.append([len(text),len(text)+len(v),k]);text+=v
                else:text+=p
            rows.append(dict(text=text,spans=spans,lang=lang))
    (P/(split+'.json')).write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
if __name__=='__main__':generate()
