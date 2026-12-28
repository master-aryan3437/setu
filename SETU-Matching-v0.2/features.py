from pathlib import Path
import sys,os,re,json,itertools,unicodedata
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
P=Path(__file__).resolve().parent
OLD=P.parent/'SETU-Matching'
sys.path[:0]=[str(OLD),str(P.parent/'.matchlibs')]
import match as baseline
from functools import lru_cache
from difflib import SequenceMatcher
import numpy as np
from scipy.sparse import csr_matrix
from datetime import date
def save(k,data):(P/(k+'.json')).write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf8')
def load(k):return json.loads((P/(k+'.json')).read_text(encoding='utf8'))
# Unambiguous extraction for the three simulated summary formats only.
def extract(text):
    m=re.search(r'(?:mentions |जबाबात |बयान में )(.+?)(?:\. Reported journey on | हे नाव नमूद आहे\. प्रवासाची नोंद | का नाम दर्ज है। यात्रा का विवरण )([0-9—-]+)(?: from |, )(.+?)(?: to | ते | से )(.+?)(?:\.|।)',text)
    if not m:return {}
    return {key:None if val=='—' else val for key,val in zip(['name','date','origin','destination'],m.groups())}
def enrich(r):
    d=extract(r.get('narrative',''))
    a=r['person'].copy();b=r['incident'].copy()
    for k in ['date','origin','destination']:
        if not b.get(k):b[k]=d.get(k)
    name=d.get('name','').split()
    if not a.get('given') and name:a['given']=name[0]
    if not a.get('surname') and len(name)==2:a['surname']=name[1]
    return dict(r,person=a,incident=b)
cons=dict(zip('कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसहळ','k kh g gh n ch chh j jh n t th d dh n t th d dh n p ph b bh m y r l v sh sh s h l'.split()))
vowels=dict(zip('अआइईउऊएऐओऔऋािीुूेैोौृं','a a i i u u e ai o au ri a i i u u e ai o au ri n'.split()))
@lru_cache(None)
def latin(x):
    x=unicodedata.normalize('NFKC',x).casefold()
    out=''
    for i,c in enumerate(x):
        if c in cons:
            out+=cons[c]
            if i+1<len(x) and x[i+1] in cons:out+='a'
        else:out+=vowels.get(c,c if 'a'<=c<='z' else '')
    return out
@lru_cache(None)
def sound(x):
    s=latin(x).replace('w','v').replace('ph','f').replace('ee','i').replace('oo','u')
    return re.sub(r'(.)\1+',r'\1',re.sub('h','',s))
@lru_cache(None)
def name_features(x,y):
    if not x or not y:return (0,0,0,0,0,0)
    u,v=sound(x),sound(y)
    if not u or not v:return (0,0,0,0,0,0)
    if min(len(x),len(y))==1:
        return (.45 if u[0]==v[0] else 0,0,0,1,int(u[0]!=v[0]),1)
    root=lambda a:a[0]+re.sub('[aeiou]','',a[1:])
    return (max(SequenceMatcher(None,u,v).ratio(),baseline.sim(x,y)),int(u==v),int(root(u)==root(v)),0,int(u[0]!=v[0]),1)
def indices(rows):
    i,j=np.triu_indices(len(rows),1)
    places=np.array([r['district'] for r in rows])
    diff=places[i]!=places[j]
    return i[diff],j[diff]
def third(n,i,j,strong):
    # Number of other reports with strong, independently observed pair evidence to both.
    a=csr_matrix((np.ones(strong.sum(),np.float32),(i[strong],j[strong])),shape=(n,n))
    a=a+a.T
    return np.minimum(3,np.asarray((a@a)[i,j]).ravel())
def build(rows,idx,task):
    i,j=idx;n=len(rows)
    F={}
    def field(t,k):return [r[t].get(k) for r in rows]
    def agree(t,k):
        values=field(t,k)
        lut={v:q+1 for q,v in enumerate(set(values)) if v}
        a=np.array([lut.get(v,0) for v in values])
        seen=(a[i]>0)&(a[j]>0)
        eq=seen&(a[i]==a[j])
        F[k]=eq;F[k+'_conflict']=seen&~eq
        return eq
    def gap(t,k):
        a=np.array([baseline.day(v) if v and k=='date' else (v or 0) for v in field(t,k)])
        delta=np.where((a[i]>0)&(a[j]>0),abs(a[i]-a[j]),-1)
        F[k+'_gap']=np.minimum(delta,45)
        F[k+'_missing']=delta<0
        return delta
    def names(k):
        values=field('person',k)
        u=list(dict.fromkeys(values));mapping={v:a for a,v in enumerate(u)}
        a=np.array([mapping[v] for v in values])
        table=np.array([[name_features(x,y) for y in u] for x in u],np.float32)
        vals=table[a[i],a[j]].T
        for key,v in zip(['similarity','sound','skeleton','initial','different_start','observed'],vals):F[k+'_'+key]=v
        return vals[0]
    if task=='person':
        g,s,r=[names(k) for k in ['given','surname','relative']]
        d=gap(task,'age')
        home,mark,contact=[agree(task,k) for k in ['home','mark','contact']]
        F['name_strength']=g*s
        F['corroboration']=mark.astype(int)+contact+(r>=.78)
        F['shared_household_only']=contact&(g<.6)
        support=((g>=.62)|((g==np.float32(.45))&(F['given_initial']==1))).astype(int)+(s>=.64)+(r>=.68)+((d>=0)&(d<=4))+home+mark+contact
        # A journey can add context, but never satisfies the two identity fields rule.
        valid=(support>=2)
        F['identity_count']=support
        F['other_reports']=third(n,i,j,(g>=.72)&(support>=4)&(F['corroboration']>=1)&(d<=4))
    d=gap('incident','date')
    orig,dest,stop,site,van,ag,sector=[agree('incident',k) for k in ['origin','destination','pickup','worksite','vehicle','agency','sector']]
    F['route']=orig&dest
    F['route_time']=orig&dest&(d>=0)&(d<=4)
    F['specific_agreements']=stop.astype(int)+site+van
    F['journey_support']=orig.astype(int)+dest+stop+site+van+ag+sector+((d>=0)&(d<=4))
    F['journey_conflicts']=sum(F[k+'_conflict'].astype(int) for k in ['origin','destination','pickup','worksite','vehicle','agency','sector'])
    if task=='incident':
        valid=F['journey_support']>=2
        F['repeat_trip']=ag&(d>4)
        F['other_reports']=third(n,i,j,(F['journey_support']>=4)&(F['journey_conflicts']==0)&(d<=4))
        # Distinguish conflicting trip details from a disagreement on operator or route.
        F['specific_conflicts']=sum(F[k+'_conflict'].astype(int) for k in ['pickup','vehicle','worksite','sector'])
        F['route_conflicts']=F['origin_conflict'].astype(int)+F['destination_conflict']
        # For clear corroborating records, check whether they contradict the other endpoint.
        strong=(F['journey_support']>=4)&(F['journey_conflicts']==0)&(d<=4)
        inconsistent=(F['specific_conflicts']>0)|(d>4)
        def adj(mask):
            a=csr_matrix((np.ones(mask.sum(),np.float32),(i[mask],j[mask])),shape=(n,n))
            return a+a.T
        links=adj(strong)
        conflict=links@adj(inconsistent&valid)
        F['contradicting_reports']=np.minimum(4,np.asarray((conflict+conflict.T)[i,j]).ravel())
        F['weak_support']=third(n,i,j,valid&(F['specific_conflicts']==0)&(d<=4)&(F['journey_support']>=3))
    return np.stack(list(F.values()),axis=1).astype('f'),valid,list(F)
def predict_bundle(rows,idx,task,model):
    x,valid,cols=build(rows,idx,task)
    assert cols==model['columns']
    raw=model['tree'].predict(x,output_margin=True)
    z=model['calibrator'].predict_proba(raw[:,None])[:,1]
    return np.where(valid,z,0.)

