from hybrid_voice import compare
pairs=[
 ('त्याने धमकी दिली नाही','त्याने धमकी दिली','negation'),
 ('उसने धमकी दी','उसने धमकी नहीं दी','negation'),
 ('पगार 15000','पगार 5000','number'),
 ('पुणे येथे काम','नाशिक येथे काम','location'),
 ('मुझे धमकी दी','मुझे मारा','subject matter'),
 ('धमकी नहीं दी वेतन मिला','धमकी दी वेतन नहीं मिला','possible scope'),
 ('मला पगार','', 'missing transcript'),
 ('परवानगी न','परवानगी','incomplete denial'),
 ('मुझे १५००० मिले','मुझे 15000 मिले',None),
 ('मी पुणे येथे काम केले नाही','मी पुणे येथे काम केले नाही.',None),
 ('मैंने काम नहीं किया','मैंने काम नहीं किया।',None),
 ('I was paid','i was paid.',None)]
for a,b,want in pairs:
    issues=compare(a,b)['issues']
    assert (want in issues if want else not issues),(a,b,issues)
print(len(pairs),'controlled comparisons passed')
