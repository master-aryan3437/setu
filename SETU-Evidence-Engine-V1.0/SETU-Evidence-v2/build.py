"""Build the v2 extension without writing to the old corpus."""
from pathlib import Path
from collections import Counter,defaultdict
import csv,hashlib,json,re,unicodedata,random
P=Path(__file__).resolve().parent
D=P/'data'
OLD=P.parent/'SETU-Evidence-7K'/'data'
names=json.loads((OLD/'label_order.json').read_text())
langs=['en','mr','hi','mr-Latn','hi-Latn','mr-en','hi-en']
def norm(t):
    return ''.join(c for c in unicodedata.normalize('NFKC',t).casefold() if unicodedata.category(c)[0] in 'LMN')
def save(name,rows):
    (D/(name+'.jsonl')).write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows),encoding='utf8',newline='\n')
def old(part):
    return [json.loads(s) for s in (OLD/(part+'.jsonl')).read_text(encoding='utf8').splitlines()]
def forms(line):
    en,m,h,rm,rh=line.split('|')
    def pick(t,i):
        assert t.count('[')==t.count(']')==1
        return re.sub(r'\[([^/]+)/([^\]]+)\]',lambda x:x.group(i),t)
    return [en,pick(m,1),pick(h,1),rm,rh,pick(m,2),pick(h,2)]
def make():
    original={split:old(split) for split in ('train','test','validation')}
    ref={n:h for h,n in [s.split() for s in (OLD/'sha256.txt').read_text().splitlines()]}
    for filename,h in ref.items():
        assert hashlib.sha256((OLD/filename).read_bytes()).hexdigest()==h
    part=None;idx=0;extra=[];challenge=[];pairs=defaultdict(list)
    for line in (P/'contrast.txt').read_text(encoding='utf8').splitlines():
        if not line or line.startswith('#'):continue
        if line[0]=='@':part=line[1:];continue
        if line[0]==':':
            target=line[1:].strip()
            assert target in names
            continue
        sign=line[0];assert sign in '+-='
        if sign=='+':idx+=1
        fid=f'V2-{idx:03}'
        for lang,text in zip(langs,forms(line[1:])):
            labels=[target]+(['FORCED_WORK'] if target=='DEBT_COERCION' and sign=='+' else [])
            spans=[dict(label=k,assertion='AFFIRMED' if sign=='+' else 'NEGATED',quote=text,start=0,end=len(text)) for k in labels] if sign!='=' else []
            d=dict(id=fid+sign+lang,family=fid,split=part,lang=lang,text=text,labels=[int(sign=='+' and k in labels) for k in names],loss_mask=[1]*12,claims=spans,mode={'+':'single','-':'counter','=':'background'}[sign],source='FIRST_PERSON',annotation='authored_synthetic_unreviewed',synthetic=True,pattern_ids=[fid+sign],contrast_target=target)
            pairs[fid,lang].append(d)
            (extra if part=='train' else challenge).append(d)
    for group in pairs.values():
        assert len(group)==2 and group[0]['contrast_target']==group[1]['contrast_target']
        assert sum(group[0]['labels'])>=1 and sum(group[1]['labels'])==0
    # One additional rendering per new training example: a second-hand quotation.
    # Choose the same frame for both polarities and all translations of a pair.
    frames=[
    'A co-worker wrote|सोबत काम करणाऱ्या व्यक्तीने लिहिलं|एक साथी ने लिखा|Sobat kaam karnarya vyaktine lihila|Saath kaam karne wale ne likha',
    'The caller said|फोनवर असं सांगितलं|फोन पर बताया गया|Phone var asa sangitla|Call par bataya gaya',
    'My neighbour sent me this message|शेजाऱ्यांचा संदेश आला|पड़ोसी का संदेश मिला|Shejaryancha msg ala|Padosi ka msg mila',
    'The statement reads|जबाबात नमूद आहे|बयान में लिखा है|Jababat asa lihilay|Bayan mein likha hai',
    'A relative told me|माझ्या नातेवाइकाने सांगितलं|मेरे रिश्तेदार ने कहा|Mazya natevaikane sangitla|Mere rishtedar ne bola',
    'One of the workers explained|कामगारांपैकी एकाने सांगितलं|एक मजदूर ने बताया|Eka kamgarane sangitla|Ek mazdoor ne kaha',
    'My friend left me a voice note|मित्राचा आवाजातला संदेश आला|मेरे दोस्त का वॉइस नोट आया|Mitrane voice note pathavli|Dost ka voice note aaya']
    quotes=[]
    for d in extra:
        ix=int(d['family'][3:])%len(frames)
        prefix=frames[ix].split('|')[[0,1,2,3,4,1,2][langs.index(d['lang'])]]+' — “'
        claims=[dict(c,start=len(prefix),end=len(prefix)+c['end']) for c in d['claims']]
        quotes.append(dict(d,id=d['id']+'-q',text=prefix+d['text']+'”',source='SECOND_HAND',claims=claims,annotation='quoted_augmentation_unreviewed'))
    parts={**original,'train':original['train']+extra+quotes,'challenge':challenge}
    seen=set();span_sets={};families=set()
    stats={}
    for split,rows in parts.items():
        f={r['family'] for r in rows};assert not f&families;families.update(f)
        span_sets[split]=set()
        for d in rows:
            assert d['split']==split and len(d['labels'])==len(d['loss_mask'])==12
            key=norm(d['text']);assert key not in seen,d['id']
            seen.add(key)
            assert '[' not in d['text'] and ']' not in d['text']
            assert [int(any(c['label']==l and c['assertion']=='AFFIRMED' for c in d['claims'])) for l in names]==d['labels']
            assert [int(not any(c['label']==l and c['assertion'] in ('QUESTION','UNCERTAIN') for c in d['claims'])) for l in names]==d['loss_mask']
            for c in d['claims']:
                assert d['text'][c['start']:c['end']]==c['quote']
                span_sets[split].add(norm(c['quote']))
            if d['lang'].endswith('-en'):assert re.search('[a-zA-Z]',d['text']) and re.search('[\u0900-\u097f]',d['text'])
        stats[split]=dict(rows=len(rows),families=len(f),languages=Counter(d['lang'] for d in rows),positive_targets=dict(zip(names,map(sum,zip(*(d['labels'] for d in rows))))),distinct_normalized_claims=len(span_sets[split]))
    for k,v in span_sets.items():
        for j,u in span_sets.items():
            if k!=j:assert not u&v,(k,j,u&v)
    oldspans={norm(c['quote']) for d in original['train'] for c in d['claims']}
    stats['original_train_claims']=len(oldspans)
    stats['new_primary']=len(extra);stats['new_quoted']=len(quotes)
    stats['direct_train_counterpairs']=len(extra)//14
    stats['challenge_counterpairs']=len(challenge)//14
    stats['training_overlap_with_challenge']=0
    D.mkdir(exist_ok=True)
    for k,v in parts.items():
        if k in ['test','validation']:(D/(k+'.jsonl')).write_bytes((OLD/(k+'.jsonl')).read_bytes())
        else:save(k,v)
    (D/'label_order.json').write_bytes((OLD/'label_order.json').read_bytes())
    with (D/'review_pairs.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['split','family','lang','target','positive','counterexample','negative_type','decision','notes'])
        for a,b in pairs.values():w.writerow([a['split'],a['family'],a['lang'],a['contrast_target'],a['text'],b['text'],b['mode'],'',''])
    (D/'checks.json').write_text(json.dumps(stats,indent=2),encoding='utf8')
    print(stats)
if __name__=='__main__':make()
