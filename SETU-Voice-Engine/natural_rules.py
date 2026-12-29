"""V0.5 review rules. The extra pass is correlated with the first, not a third vote."""
from review import tokens,CUES
from hybrid_voice import compare
EXTRA=set("नसते नसतो नसतात नसता नसतील नसेल नसे नकोच नका नव्हतो नव्हतीस नव्हत्या नव्हतं नव्हत नव्हे नीत नाहीतच नाहीतरी नसणे नसणेच नसून नसल्यामुळे नसल्यास नसला नसली नसले नसलेल्या नसलेले नसलेला नसलेली नसतीलच नयेच नाहीसा".split())-{'नीत','नाहीसा','नाहीतरी'}
def expanded(text):
    return [w for w in tokens(text) if w in CUES|EXTRA or w.endswith("n't")]
def evaluate(a,b,c):
    diff=compare(a,b)
    readings=[a,b,c]
    cue_lists=[expanded(t) for t in readings]
    issues=diff['issues']
    if len(set(map(tuple,cue_lists)))>1 and 'negation' not in issues:
        issues.append('negation')
    if len(set(map(len,cue_lists)))>1:issues.append('negative word count')
    if not c.strip():issues.append('empty extra pass')
    extra=compare(a,c)
    for key in ('location','number','subject matter','incomplete denial','repeated wording','possible scope'):
        if key in extra['issues'] and key not in issues:issues.append(key)
    sizes=[len(tokens(t)) for t in readings]
    if max(sizes)>=5 and 2*min(sizes)<max(sizes):issues.append('possible omitted passage')
    diff['cueLists']=cue_lists
    return diff
