from pipeline import *
warm()
r=next(r for r in seed if r['id']=='SIM-3926919286D')
new=dict(r,id='DEMO-7E712C3CC4',district='Nanded',language='mr',statement='उचल फेडण्यासाठी माझ्याकडून जबरदस्तीने काम करून घेतलं.')
new['person']=dict(given='Demo',surname='Sen',age=33,relative='Vijaya',contact='HOUSE-DEMO-NEW',home='Satara',mark=None)
new['incident']=dict(r['incident'],date='2026-06-18',vehicle='vehicle-DEMO-ONE')
s=analyse(seed,new)
p={**new['person'],**new['incident'],**{k:new[k] for k in ['district','language','statement']}}
p['age']=str(p['age'])
for k,data in [('second',p),('second_result',s)]:
    (P/(k+'.json')).write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')),encoding='utf8')
print([(k,[a for a in v if new['id'] in a]) for k,v in s['matches'].items()])
print([(v['a'],v['b'],v['score'],v['queue'],v['support']) for v in s['links'] if v['review'] and new['incident']['agency'] in [v['a'],v['b']]])
