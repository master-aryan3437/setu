"""Narrative review only. Reuse the resident XLM-R encoder."""
from fir_heads import Heads,encode,project,words,links
from fir import norm
import re
model=Heads()
def enrich(report,encoder):
    t=report['text']
    if len(t)>5000 or not words(t):raise ValueError('Select one short narrative with readable words.')
    x=encode(encoder,[t])[0]
    ents,edges=model.predict(t,x,.4)
    pred=project(ents,edges,.4)
    fields={};sources={}
    for e in ents:
        if e['role']=='age' and norm(e['value']).isdecimal() and int(norm(e['value']))<18:
            raise ValueError('Use only fictional adult reports.')
    for k,(v,line) in pred.items():
        if k=='subject':
            fields.update(given=v.split()[0],surname=v.split()[-1])
            sources.update(given=line,surname=line)
        elif k!='recruiter':
            fields[k]=v;sources[k]=line
    warnings=[w for w in report['warnings'] if 'No reliable fields' not in w]
    if 'subject' not in pred:warnings.append('No unique subject accepted. Verify all people manually.')
    if 'recruiter' in pred:warnings.append('Recruiter name shown for review only. Confirm the correct simulation token before linking.')
    if 'statement' in report['fields']:
        fields['statement']=report['fields']['statement'];sources['statement']=report['sources']['statement']
    report.update(entities=ents,edges=edges,baseline=report['fields'],fields=fields,sources=sources,warnings=warnings)
    return report
