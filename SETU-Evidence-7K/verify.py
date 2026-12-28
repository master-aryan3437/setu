"""Mechanical integrity checks. Does not assess truth, fluency or label semantics."""
from pathlib import Path
from collections import Counter,defaultdict
from itertools import combinations
import json, csv, re, unicodedata, hashlib, random
P=Path(__file__).resolve().parent/'data'
labels=json.loads((P/'label_order.json').read_text(encoding='utf8'))
assert len(set(labels))==12
splits=['train','validation','test']
langs=['en','mr','hi','mr-Latn','hi-Latn','mr-en','hi-en']
def norm(s):return re.sub(r'[\W_]+','',unicodedata.normalize('NFKC',s).casefold().replace(' ',''))
def key(s):return ''.join(c for c in unicodedata.normalize('NFKC',s).casefold() if unicodedata.category(c)[0] in 'LNM')
families=defaultdict(list)
seen=set()
ids=set()
stats={}
quote_sets={}
patterns={}
rows=[]
for split,m in zip(splits,[14,3,3]):
    batch=[json.loads(line) for line in (P/f'{split}.jsonl').read_text(encoding='utf8').splitlines()]
    assert len(batch)==350*m
    count=Counter(d['lang'] for d in batch)
    assert count==dict(zip(langs,[m*n for n in (100,100,100,15,10,15,10)]))
    patterns[split]=set()
    quote_sets[split]=set()
    for d in batch:
        s=d['text']
        assert d['split']==split and d['synthetic'] and d['id'] not in ids and len(s)>12 and '\ufffd' not in s
        assert not any(z in s for z in ['|','{','}','http','@'])
        assert key(s) not in seen
        seen.add(key(s));ids.add(d['id'])
        assert bool(re.search('[\u0900-\u097f]',s))==(d['lang'] in ['mr','hi','mr-en','hi-en'])
        assert bool(re.search('[a-zA-Z]',s))==(d['lang'] not in ['mr','hi'])
        families[d['family']].append(d)
        assigned=[0]*len(labels); masks=[1]*len(labels)
        patterns[split].update(d['pattern_ids'])
        for c in d['claims']:
            assert 0<=c['start']<c['end']<=len(s) and c['quote']==s[c['start']:c['end']]
            quote_sets[split].add(key(c['quote']))
            j=labels.index(c['label'])
            assert c['assertion'] in ['AFFIRMED','NEGATED','UNCERTAIN','QUESTION']
            if c['assertion']=='AFFIRMED':assigned[j]=1
            if c['assertion'] in ('UNCERTAIN','QUESTION'):masks[j]=0
        assert d['labels']==assigned and d['loss_mask']==masks
        expected=set()
        for t in d['pattern_ids']:
            cat,form=t.split('.')
            if cat=='NONE':continue
            a='QUESTION' if form=='-1' else 'NEGATED' if form in ['5','7','9'] else 'UNCERTAIN' if d['mode']=='uncertain' else 'AFFIRMED'
            expected.add((cat,a))
            if cat=='DEBT_COERCION' and a in ('UNCERTAIN','AFFIRMED'):expected.add(('FORCED_WORK',a))
        assert expected=={(c['label'],c['assertion']) for c in d['claims']}
    pos={label:sum(d['labels'][k] for d in batch) for k,label in enumerate(labels)}
    assert min(pos.values())>0
    rows+=batch
    stats[split]={'rows':len(batch),'families':len(set(d['family'] for d in batch)),'languages':count,'modes':Counter(d['mode'] for d in batch),'positive_rows_by_label':pos,'claim_annotations':sum(len(d['claims']) for d in batch),'distinct_normalized_claim_texts':len(quote_sets[split]),'ignored_target_cells':sum(d['loss_mask'].count(0) for d in batch)}
for a,b in combinations(splits,2):
    assert not patterns[a]&patterns[b]
    assert not quote_sets[a]&quote_sets[b]
assert len(families)==2000 and len(seen)==7000
for family,group in families.items():
    assert len(group) in (3,4)
    assert {'en','mr','hi'}<={d['lang'] for d in group}
    for field in ['split','source','mode','pattern_ids','labels','loss_mask']:
        assert all(d[field]==group[0][field] for d in group)
# Greedy queue covering all base expressions in each core language, plus every
# available Roman pattern and examples of English switches. No manual decisions.
coverage=set()
def keys(d):
    return {(d['lang'],p) for p in d['pattern_ids']}
queue=[]
for d in sorted(rows,key=lambda d:-len(d['pattern_ids'])):
    if keys(d)-coverage:
        coverage.update(keys(d))
        queue.append(d)
random.Random(28).shuffle(queue)
def table(name,records,review=False):
    with (P/name).open('w',encoding='utf-8-sig',newline='') as f:
        out=csv.writer(f)
        header=['id','split','lang','text','source','assertions','ignored_targets']+labels
        if review:header+=['decision','correction','notes']
        out.writerow(header)
        for d in records:
            out.writerow([d['id'],d['split'],d['lang'],d['text'],d['source'],' / '.join(c['label']+'='+c['assertion'] for c in d['claims']),','.join(k for k,v in zip(labels,d['loss_mask']) if not v)]+d['labels']+(['','',''] if review else []))
table('all.csv',rows)
if not (P/'review_queue.csv').exists():table('review_queue.csv',queue,True)
report={'status':'PASS - mechanical checks only','rows':len(rows),'families':len(families),'distinct_texts_normalized':len(seen),'distinct_claim_texts_normalized':sum(map(len,quote_sets.values())),'unique_core_patterns':len(set.union(*patterns.values())),'cross_split_shared_core_patterns':0,'cross_split_shared_normalized_claim_texts':0,'review_queue_rows':len(queue),'patterns_by_language':dict(Counter(l for l,k in coverage)),'partitions':stats}
(P/'checks.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
files=[P/f'{split}.jsonl' for split in splits]+[P/'label_order.json',P/'all.csv']
(P/'sha256.txt').write_text(''.join(hashlib.sha256(path.read_bytes()).hexdigest()+'  '+path.name+'\n' for path in files),encoding='utf8')
print(json.dumps(report,indent=2))

