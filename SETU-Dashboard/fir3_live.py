"""Adapt V0.3 proposals to the single-person review form."""
from fir3 import infer,project,norm,roman,re,words,denied
def enrich(report,encoder):
    t=report['text']
    if not words(t):raise ValueError('Use a readable adult narrative.')
    if re.search(r'(?:\bage[d]?|\bvay|\bumar|\bumra|वय|उम्र|आयु)\s*[:=-]?\s*(?:1[0-7]|[0-9])\b',norm(t),re.I):
        raise ValueError('Use fictional adult examples only.')
    entities,edges,pred,notes,baseline=infer(encoder,t)
    # Post-benchmark display safeguard. Never present speculative recruiter links.
    if re.search(r'असा(?:वी|वा|वे|वेत)|वाटते|वाटतं|बहुधा|कदाचित|ऐकिव|हो सकत|लगता है|संभवतः|\b(?:asav[iae]|vatate|bahudha|lagta hai|ho sakta|presumably|apparently|suspected|guess)\b',t,re.I):
        edges=[e for e in edges if e['role']!='recruiter']
        pred.pop('recruiter',None)
        for ent in entities:
            if ent['role']=='recruiter':ent['role']='uncertain'
        notes.append('Speculative wording detected. Recruiter links withheld for verification.')
    fields={};sources={}
    if baseline is not None:
        report['previous']={k:v for k,(v,n) in project(*baseline,.4).items()}
    else:notes.append('Long report processed in windows. V0.2 cannot process the entire passage.')
    if roman.search(t):notes.append('Check Romanised names and select Marathi or Hindi manually if needed.')
    if report.get('ambiguous'):
        pred={};edges=[];notes.append('Conflicting identities detected. Select one complete person-specific excerpt.')
    for k,(v,line) in pred.items():
        if k=='subject':
            fields.update(given=v.split()[0],surname=v.split()[-1])
            sources.update(given=line,surname=line)
        elif k!='recruiter':
            fields[k]=v;sources[k]=line
    if 'recruiter' in pred:notes.append('Recruiter is a reported role only. No recruiter identity or graph token will be assigned.')
    if 'subject' in pred and 'statement' in report['fields']:
        fields['statement']=report['fields']['statement'];sources['statement']=report['sources']['statement']
    report.update(version='V0.3',entities=entities,edges=edges,baseline=report['fields'],fields=fields,sources=sources,
        warnings=notes+[w for w in report['warnings'] if 'No reliable fields' not in w])
    return report
