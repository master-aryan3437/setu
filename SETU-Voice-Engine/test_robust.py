from robust import clean,markers,analyse
import numpy as np
for n in (8000,18103,256000):
 for x in (np.zeros(n,np.float32),np.random.default_rng(2).normal(0,.1,n).astype('float32')):
    y=clean(x);assert y.shape==x.shape and np.all(np.isfinite(y)) and np.max(abs(y))<=1
for t in ['नाई','नाय','नायी','न्हवतं','नाईये']:assert markers(t)==[t]
assert len(markers('नाई नाई'))==2
assert 'possible regional negative form' in analyse('नाय','नाही','नाही','नाही')['issues']
assert 'possible self-correction' in analyse('पुणे म्हणजे मुंबई','पुणे','पुणे','पुणे')['issues']
assert 'ambiguous particle · check न / ना in context' in analyse('बघ ना','बघ','बघ','बघ')['issues']
assert 'negative word count' in analyse('पगार मिळाला नाही','पगार मिळाला नाही','पगार मिळाला नाही','पगार मिळाला')['issues']
assert not analyse(*(['घरी काम केले']*4))['issues']
print('Noise, silence, variants, ambiguity and correction checks passed')
