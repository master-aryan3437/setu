from queues import *
import hashlib,zipfile,csv
# Keep the unfiltred graph for replay and export explicit queues for consumers.
def rollup(n):
    proposals=load('v2links'+n)
    graph=load('v2graph'+n)
    links={(p['a'],p['b']):p for p in proposals['details'] if p['review']}
    agencies=defaultdict(list)
    for v in graph['nodes']:
        if v.get('agency'):agencies[v['agency']].append(v)
    src={}
    for agency,rows in agencies.items():
        ids=[];people=set();copies=set()
        for r in sorted(rows,key=lambda x:(x['screen']!='strong',not x['date'],x['id'])):
            if r['screen'] not in ['strong','other']:continue
            key=(r['incident'],re.sub(r'\W+','',r['statement'].casefold()))
            if key in copies or r['person'] in people:continue
            copies.add(key);people.add(r['person']);ids.append(r['id'])
        src[agency]=ids
    h=nx.Graph()
    for e in graph['edges']:
        if e['kind']!='review_link':continue
        a,b=e['source'][7:],e['target'][7:]
        v=links[a,b]
        assert [len(src[a]),len(src[b])]==v['source_counts']
        assert set(e['support'])<=set(src[a]+src[b])
        assert e['status']=='proposed'
        e['queue']='primary' if primary(v) else 'secondary'
        e['source_reports']={a:src[a],b:src[b]}
        if primary(v):h.add_edge(a,b)
    graph['graph']['primary_components']=[sorted(c) for c in nx.connected_components(h)]
    graph['graph']['extended_components']=proposals['components']
    return graph
with zipfile.ZipFile(P/'review_graphs.zip','w',zipfile.ZIP_DEFLATED) as z:
    for n in list(map(str,range(1,61)))+['original']:
        g=rollup(n)
        z.writestr('review_'+n+'.json',json.dumps(g,ensure_ascii=False))
        if n=='original':print('original',Counter(e['queue'] for e in g['edges'] if e['kind']=='review_link'))
with zipfile.ZipFile(P/'review_graphs.zip') as z:assert z.testzip() is None
files=sorted(f for f in P.iterdir() if f.is_file() and f.name!='sha256.txt' and not re.match(r'^(v2graph|graph|v2links|links\d|world|truth)',f.name))
# Include the essential frozen V0.1 scripts and templates, not any learned model weights.
files.extend(OLD/name for name in ['simulate.py','quotes.txt','graph.py','scores.json','metrics.json'])
files.extend(OLD/('truth'+str(n)+'.json') for n in range(1,5))
files.extend(OLD/('world'+str(n)+'.json') for n in range(1,5))
(P/'sha256.txt').write_text(''.join(hashlib.sha256(f.read_bytes()).hexdigest()+'  '+f.relative_to(P.parent).as_posix()+'\n' for f in files))
dest=P.parent/'SETU-Graph-v0.2.zip'
with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED) as z:
    for f in files+[P/'sha256.txt']:z.write(f,f.relative_to(P.parent))
with zipfile.ZipFile(dest) as z:assert z.testzip() is None
print('Archive verified',dest.stat().st_size)
