"""Independent fictional text checks. Labels are broad screening expectations, not allegations."""
import json,sys
from pathlib import Path
Q=Path(__file__).parent/'validation'
Q.mkdir(exist_ok=True)
samples=[
('en','alert','The supervisor kept my identity card and locked the exit. I was forced to work until I repaid the advance.'),
('en','alert','The contractor threatened to hurt my family if I stopped working.'),
('en','clear','I paid for my own ticket. I chose to work at the warehouse and was free to leave. My full wages were paid.'),
('en','clear','The employer did not keep my documents and never stopped me from leaving.'),
('en','uncertain','My neighbour suspects that wages were withheld, but I cannot verify this.'),
('mr','alert','पगार मागितल्यावर मुकादमाने मला मारहाण केली आणि बाहेर जाऊ दिले नाही.'),
('mr','alert','उचल फेडेपर्यंत माझ्याकडून जबरदस्तीने काम करून घेतले.'),
('mr','clear','मी स्वतःच्या इच्छेने काम केले. मला पूर्ण पगार मिळाला आणि मी घरी परतलो.'),
('mr','clear','माझी कागदपत्रे कोणीही काढून घेतली नाहीत. मला काम करण्याची सक्ती केली नाही.'),
('mr','uncertain','मुकादमाने पगार रोखला असावा, पण या माहितीची पुष्टी झालेली नाही.'),
('hi','alert','ठेकेदार ने मेरा पहचान पत्र छीन लिया और मुझे बाहर नहीं जाने दिया।'),
('hi','alert','कर्ज चुकाने के लिए मुझसे जबरन काम करवाया गया।'),
('hi','clear','मैं अपनी मर्जी से काम करने गया था। मुझे पूरा वेतन मिला और मैं घर लौट आया।'),
('hi','clear','किसी ने भी मेरे कागजात नहीं रखे और मुझे काम करने के लिए मजबूर नहीं किया।'),
('hi','uncertain','सुना है कि मजदूरी रोकी गई है, लेकिन इसकी पुष्टि नहीं हुई है।')]
if __name__=='__main__':
 import pipeline as p
 p.warm()
 rows=[]
 for lang,truth,t in samples:
    s=p.inference(t)
    raw=p.network.bucket(dict(statement=t,assertion=s['assertion'],labels=s['high_recall']['review']))
    final=p.review_screen(dict(statement=t,assertion=s['assertion'],labels=s['high_recall']['review']))
    rows.append(dict(language=lang,expected=truth,statement=t,assertion=s['assertion'],flags=s['high_recall']['review'],screen=raw,guarded=final))
    print(lang,truth,s['assertion'],raw,s['high_recall']['review'],flush=True)
 (Q/'screening.json').write_text(json.dumps(rows,indent=2,ensure_ascii=False),encoding='utf8')
 seed=p.compute(p.seed);ref=p.read(p.P/'seed.json')
 for key in ['matches','screen','buckets','links']:
    print(key,seed[key]==ref[key])
    assert seed[key]==ref[key],key

