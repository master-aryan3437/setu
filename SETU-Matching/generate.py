"""Fictional adult records. IDs are random and truth is stored separately."""
import random,json,csv
from pathlib import Path
from datetime import date,timedelta
P=Path(__file__).resolve().parent
D=P/'data'
districts='Pune|Satara|Sangli|Kolhapur|Solapur|Nashik|Nagpur|Thane|Jalgaon|Ahmednagar|Dhule|Beed|Latur|Nanded|Raigad|Wardha'.replace('Ahmednagar','Ahilyanagar').split('|')
first='Asha/आशा/Aasha Nisha/निशा/Neesha Sunita/सुनीता/Sunitha Pooja/पूजा/Puja Kiran/किरण/Kiran Meena/मीना/Mina Rani/राणी/Raani Anjali/अंजली/Anjalee Sagar/सागर/Saagar Ganesh/गणेश/Ganesh Akash/आकाश/Aakash Rohit/रोहित/Rohith Vijay/विजय/Vijay Rajesh/राजेश/Rajesh Deepak/दीपक/Dipak Shilpa/शिल्पा/Shilpa Neha/नेहा/Nehaa Kavita/कविता/Kavitha Nitin/नितीन/Niteen Sachin/सचिन/Sachin'.split()
last='Patil/पाटील/Patel Jadhav/जाधव/Jadhaw Shinde/शिंदे/Shindey More/मोरे/Morey Pawar/पवार/Powar Deshmukh/देशमुख/Deshmukh Gaikwad/गायकवाड/Gaikwad Kale/काळे/Kaley Chavan/चव्हाण/Chavhan Kamble/कांबळे/Kamble Bhosale/भोसले/Bhosle Kadam/कदम/Kadam'.replace('/Patel','/Paatil').split()
marks=['left wrist scar','right elbow scar','forehead scar','left cheek mole','right hand birthmark','left ankle scar','chin scar','right wrist scar']
sectors=['packing','construction','harvesting','tailoring','catering','warehousing']
phrases=[
['The agency paid on time. I could leave after work.','पगार वेळेवर मिळाला. कामानंतर घरी जायला मोकळीक होती.','वेतन समय पर मिला। काम के बाद जाने की पूरी छूट थी।'],
['They kept my earnings after the due date.','मुदत उलटूनही माझी मजुरी अडवली.','तारीख बीतने के बाद भी मेरी मजदूरी रोक ली गई।'],
['I was forced to keep working to repay an advance.','उचल फेडण्यासाठी मला सक्तीने काम करायला लावलं.','पेशगी चुकाने के लिए मुझसे जबरन काम करवाया।'],
['I could not call because there was no signal.','नेटवर्क नव्हतं म्हणून फोन करता आला नाही.','नेटवर्क नहीं था इसलिए फोन नहीं कर पाया।'],
['Did anyone prevent them from leaving?','त्यांना बाहेर जायला कोणी अडवलं का?','क्या किसी ने उन्हें बाहर जाने से रोका?'],
['The supervisor stopped me from calling home.','पर्यवेक्षकाने मला घरी फोन करू दिला नाही.','सुपरवाइजर ने मुझे घर फोन करने से रोका।']]
def save(k,rows):
    (D/(k+'.jsonl')).write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf8')
def generate():
    D.mkdir(exist_ok=True)
    r=random.Random(71026)
    pick=r.choice
    def chance(p):return r.random()<p
    def ident(prefix):return prefix+'-'+f'{r.getrandbits(48):012X}'
    def token(prefix,n):return f'SIM-{prefix}-{r.randrange(n):03}'
    def person(home):
        return dict(name=pick(first),family=pick(last),relative=pick(first),age=r.randint(19,47),home=home,mark=pick(marks),contact=token('HOUSE',950))
    def spelling(v,lang):
        a=v.split('/')
        s=a[1] if lang!='en' and chance(.72) else pick([a[0],a[0],a[2]])
        if s.isascii() and chance(.14) and len(s)>3:
            i=r.randrange(1,len(s)-1);s=s[:i]+s[i+1:]
        return s
    truth=[];all_ids=set()
    for split,size in [('train',240),('validation',70),('test',90)]:
        rows=[]
        for _ in range(size):
            group=ident('GROUP')
            origin,dest,third,fourth=r.sample(districts,4)
            a=person(origin)
            b=person(origin)
            if chance(.45):b.update(family=a['family'],relative=a['relative'],contact=a['contact'])
            c=person(origin)
            c.update(name=a['name'],family=a['family'],age=a['age']+r.randint(-2,2))
            if chance(.38):c.update(contact=a['contact'])
            people=[a,b,c,person(pick([origin,third]))]
            agency=token('AG',45)
            normal=chance(.35)
            when=date(2026,1,1)+timedelta(days=r.randrange(280))
            def event():
                return dict(date=when,origin=origin,destination=dest,pickup=token('STOP',30),worksite=token('SITE',85),vehicle=token('VAN',160),agency=agency,sector=pick(sectors),statement=0 if normal else r.randrange(1,6))
            one=event()
            two=event()
            two.update(date=when+timedelta(days=pick([1,2,3,7,15,21])))
            for k in ['pickup','worksite','sector','vehicle']:
                if chance(.58):two[k]=one[k]
            three=event()
            three.update(date=when+timedelta(days=pick([0,1,3,15,30])),destination=pick([third,dest]))
            if chance(.4):three['vehicle']=one['vehicle']
            events=[one,two,three]
            pids=[ident('P') for a1 in people];eids=[ident('E') for a1 in events]
            # Same person/same episode, different co-traveller, repeat trip, namesake and unrelated hire.
            layout=[(0,0,origin),(0,0,dest),(1,0,third),(0,1,fourth),(2,2,third),(3,1,origin)]
            if chance(.5):layout.append((3,1,dest))
            if chance(.4):layout.append((2,2,fourth))
            for pi,ei,reporting in layout:
                if chance(.12):reporting=pick([origin,dest,third,fourth])
                p=people[pi];ev=events[ei]
                lang=pick(['en','mr','hi'])
                j=['en','mr','hi'].index(lang)
                def obs(v,missing=.2,wrong=.075,other=None):
                    if chance(missing):return None
                    return other if other is not None and chance(wrong) else v
                surname=obs(spelling(p['family'],lang),.18)
                given=spelling(p['name'],lang)
                if chance(.1) and surname:given=given[:1]
                fields=dict(given=given,surname=surname,age=obs(max(18,p['age']+pick([0,0,0,0,1,-1,2,-2])),.13),relative=obs(spelling(p['relative'],lang),.32,other=spelling(pick(first),lang)),home=obs(p['home'],.2,other=pick(districts)),mark=obs(p['mark'],.57,other=pick(marks)),contact=obs(p['contact'],.45,other=token('HOUSE',950)))
                approx=ev['date']+timedelta(days=pick([0,0,0,0,-1,1,2,-2]))
                incident=dict(date=obs(approx.isoformat(),.10),origin=obs(ev['origin'],.14,other=third),destination=obs(ev['destination'],.19,other=fourth),pickup=obs(ev['pickup'],.32,other=token('STOP',30)),worksite=obs(ev['worksite'],.34,other=token('SITE',85)),vehicle=obs(ev['vehicle'],.4,other=token('VAN',160)),agency=obs(ev['agency'],.28,other=token('AG',45)),sector=obs(ev['sector'],.2,other=pick(sectors)))
                kind=pick(['FIR summary','Missing report','Found person note','Witness statement','Follow-up report'])
                text=phrases[ev['statement']][j] if chance(.79) else pick(phrases)[j]
                name=given+' '+(surname or '')
                day=incident['date'] or '—';start=incident['origin'] or '—';end=incident['destination'] or '—'
                summary=[f'The statement mentions {name.strip()}. Reported journey on {day} from {start} to {end}.',f'जबाबात {name.strip()} हे नाव नमूद आहे. प्रवासाची नोंद {day}, {start} ते {end}.',f'बयान में {name.strip()} का नाम दर्ज है। यात्रा का विवरण {day}, {start} से {end}।'][j]
                rid=ident('SIM');assert rid not in all_ids;all_ids.add(rid)
                rows.append(dict(id=rid,synthetic=True,record_type=kind,district=reporting,language=lang,person=fields,incident=incident,narrative=summary+' “'+text+'”',statement=text))
                truth.append(dict(id=rid,split=split,group=group,person=pids[pi],event=eids[ei],ordinary_agency=normal,namesake=pi==2))
        r.shuffle(rows);save(split,rows);print(split,len(rows))
    r.shuffle(truth);save('truth',truth)
if __name__=='__main__':generate()
