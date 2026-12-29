"""Review hints never modify the decoded text or supply matches to the graph."""
import unicodedata,re,difflib
CUES=set("नाही नाहीत नव्हता नव्हते नव्हती नको नये नाहीये नाहीच बिना नसल्याचे नसताना नाहीय नाहीं नहीं नही न मत ना नहींहै no not never neither nobody nothing without cannot can't didn't don't wasn't weren't won't couldn't".split())
PLACES="पुणे सातारा सांगली कोल्हापूर सोलापूर नाशिक नागपूर ठाणे जळगाव अहिल्यानगर धुळे बीड लातूर नांदेड रायगड वर्धा मुंबई नंदुरबार नासिक नागपुर कोल्हापुर सोलापुर".split()
def tokens(text):
    s=unicodedata.normalize('NFC',text.casefold()).replace('’',"'")
    return ''.join(c if c=="'" or unicodedata.category(c)[0] in 'LMN' else ' ' for c in s).split()
def cues(text):
    return [w for w in tokens(text) if w in CUES or w.endswith("n't")]
def places(text):
    result=[]
    for w in tokens(text):
        if len(w)<4 or w in PLACES:continue
        match=difflib.get_close_matches(w,PLACES,n=1,cutoff=.74)
        if match:result.append([w,match[0]])
    return result[:4]
def params(lang):
    # Neutral language context only. No names, locations or polarity cues.
    hint={'mr':'मराठी भाषेतील संभाषण.','hi':'हिंदी में बातचीत।'}.get(lang)
    return dict(beam_size=2,temperature=0.0,initial_prompt=hint,repetition_penalty=1.05)
def annotate(s):
    s.update(cues=cues(s['text']),places=places(s['text']))
    for w in s['words']:w['cue']=bool(cues(w['text']))
    return s
