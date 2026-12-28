from pathlib import Path
import sys,json,hashlib,csv,re
from collections import Counter
P=Path(__file__).resolve().parent
V=P.parent/'SETU-Evidence-v2'
D=P/'data'
sys.path.insert(0,str(V))
from build import names,norm
from cache import fingerprint
def read(root,k):return [json.loads(s) for s in (root/'data'/(k+'.jsonl')).read_text(encoding='utf8').splitlines()]
def make():
    D.mkdir(exist_ok=True)
    rows={k:read(V,k) for k in ['train','validation','test','challenge']}
    rows['focus']=[]
    n=len(rows['train'])
    i=0
    for line in (P/'cases.txt').read_text(encoding='utf8').splitlines():
        if line.startswith('@'):part=line[1:];continue
        if line.startswith(':'):target=line[1:];continue
        mode=line[0]
        if mode=='+':i+=1
        family=f'V21-{i:02}'
        fields=line[1:].split('|')
        assert len(fields)==5
        for j,(lang,t) in enumerate(zip(['en','mr','hi','mr-Latn','hi-Latn'],fields)):
            def add(kind,text):
                labs=[target]+(['FORCED_WORK'] if target=='DEBT_COERCION' and kind!='background' else [])
                state=dict(single='AFFIRMED',counter='NEGATED',question='QUESTION',uncertain='UNCERTAIN',background=None)[kind]
                claims=[dict(label=l,quote=text,start=0,end=len(text),assertion=state) for l in labs if state]
                rows[part].append(dict(id=family+'-'+lang+'-'+kind,family=family,lang=lang,text=text,split=part,mode=kind,claims=claims,labels=[int(k in labs and kind=='single') for k in names],loss_mask=[int(k not in labs or kind not in ['question','uncertain']) for k in names],pattern_ids=[family],contrast_target=target,source={'question':'QUESTIONER','uncertain':'SECOND_HAND'}.get(kind,'FIRST_PERSON'),synthetic=True,annotation='synthetic_unreviewed'))
            if mode!='+':add('counter' if mode=='-' else 'background',t);continue
            add('single',t)
            train=part=='train'
            u=(['This message has not been verified','या संदेशाची खात्री झालेली नाही','इस संदेश की पुष्टि नहीं हुई है','Ha msg khara ahe ka mahit nahi','Ye msg sach h ya nhi pata nahi'] if i%2 else ['A rumour, still unconfirmed','ही फक्त ऐकीव माहिती आहे','ये सिर्फ सुनी हुई बात है','Fakt aikiv mahiti aahe','Bas suni sunai baat hai']) if train else ['The following account might be wrong','पुढची माहिती चुकीची असू शकते','आगे की बात गलत हो सकती है','Pudhchi mahiti chukichi asu shakte','Aage ki baat galat bhi ho sakti h']
            q=(['Is this account true','हा जबाब खरा आहे का','क्या यह बयान सही है','He khara aahe ka','Kya ye baat sahi hai'] if i%2 else ['Can anyone confirm this','याची खात्री कोण देऊ शकेल','क्या कोई इसकी पुष्टि कर सकता है','Yachi khatri kon deu shakel','Koi confirm kar sakta h']) if train else ['Did this really happen','हे खरंच घडलं का','क्या वाकई ऐसा हुआ','Asa kharach ghadla ka','Sach me aisa hua kya']
            add('uncertain',u[j]+' — “'+t+'”')
            add('question','“'+t+'” '+q[j]+'?')
    # One informal rewrite per eligible original Romanised training statement.
    # Keep the old family and spans. Do not use any held-out text for augmentation.
    seen={norm(d['text']) for d in rows['train']}
    words={'mala':'mla','maza':'majha','nahi':'nai','nhi':'nahi','majuri':'majuri','mujhe':'muje','mazdoori':'majduri','hai':'h','kaam':'kam','paise':'pese','phone':'fone','kisi':'kisi','kiya':'kia','diya':'dia','aur':'or','mhanun':'mhnun','pan':'pn','aahe':'ahe','karne':'krne','karu':'kru','keli':'keli','gaya':'gya','liye':'lie','tyane':'tyani','par':'pr','mera':'mera','maine':'mene','kar':'kr','kaha':'kha','madad':'madat','mujhse':'mujse','paas':'pas','mila':'mila'}
    def spell(t):return re.sub('[A-Za-z]+',lambda m:words.get(m[0].lower(),m[0]),t)
    for r in rows['train'][:n]:
        if not r['lang'].endswith('Latn'):continue
        text=spell(r['text'])
        if norm(text) in seen:continue
        seen.add(norm(text))
        claims=[dict(c,quote=spell(c['quote']),start=len(spell(r['text'][:c['start']])),end=len(spell(r['text'][:c['end']]))) for c in r['claims']]
        rows['train'].append(dict(r,id='spell-'+r['id'],claims=claims,text=text,annotation='informal_spelling_unreviewed'))
    # Place fresh affirmed statements beside denials, questions or uncertain claims about another topic.
    direct=[r for r in rows['train'][n:] if r['id'].startswith('V21-')]
    for r in direct:
        if r['mode'] not in ['counter','question','uncertain']:continue
        pool=[d for d in direct if d['mode']=='single' and d['lang']==r['lang'] and d['contrast_target']!=r['contrast_target']]
        other=pool[int(r['family'][-2:])%len(pool)]
        a,b=(r,other) if int(r['family'][-2:])%2 else (other,r)
        off=len(a['text'])+1
        claims=a['claims']+[dict(c,start=c['start']+off,end=c['end']+off) for c in b['claims']]
        rows['train'].append(dict(r,id=r['id']+'-mixed',text=a['text']+' '+b['text'],source='MIXED',mode='mixed_assertion',claims=claims,labels=other['labels'],pattern_ids=[a['family'],b['family']]))
    families=set();texts=set();ids=set();spans=set()
    for k,docs in rows.items():
        fam={r['family'] for r in docs};assert families.isdisjoint(fam);families.update(fam)
        quotes=set()
        for r in docs:
            assert r['split']==k and r['id'] not in ids and norm(r['text']) not in texts,r['id']
            texts.add(norm(r['text']));ids.add(r['id'])
            for c in r['claims']:
                assert c['quote']==r['text'][c['start']:c['end']]
                quotes.add(norm(c['quote']))
            for j,l in enumerate(names):
                states={c['assertion'] for c in r['claims'] if c['label']==l}
                assert r['labels'][j]==int('AFFIRMED' in states)
                assert r['loss_mask'][j]==int(not states.intersection(['UNCERTAIN','QUESTION']))
        assert spans.isdisjoint(quotes);spans.update(quotes)
        f=D/(k+'.jsonl')
        if k in ['test','challenge','validation']:f.write_bytes((V/'data'/f.name).read_bytes())
        else:f.write_text(''.join(json.dumps(d,ensure_ascii=False)+'\n' for d in docs),encoding='utf8',newline='\n')
    (D/'label_order.json').write_bytes((V/'data/label_order.json').read_bytes())
    added=rows['train'][n:]
    stats=dict(sizes={k:len(v) for k,v in rows.items()},additions=len(added),languages=Counter(r['lang'] for r in added),modes=Counter(r['mode'] for r in added),spellings=sum(r['id'].startswith('spell') for r in added))
    print(stats,flush=True)
    (D/'checks.json').write_text(json.dumps(stats,indent=2))
    with (D/'review.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['id','lang','mode','text','claims','review'])
        for r in added:w.writerow([r['id'],r['lang'],r['mode'],r['text'],' | '.join(c['label']+' '+c['assertion'] for c in r['claims']),''])
    return added,rows['focus']
if __name__=='__main__':
    sets=make()
    from encode import init,embed,np
    model=init()
    for k,docs in zip(['added','focus'],sets):
        x=embed(model,[r['text'] for r in docs])
        np.savez(P/(k+'.npz'),x=x,sha=fingerprint(docs))

