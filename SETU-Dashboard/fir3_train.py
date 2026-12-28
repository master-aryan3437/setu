"""Train a sentence-local, two-word person span classifier on the existing frozen encoder."""
from fir_heads import *
import random
D=P.parent/'fir_v3'
D.mkdir(exist_ok=True)
roles=['none','subject','recruiter','informant','witness','excluded']
patterns=[
['Missing worker # is 24 years old|The family reported # missing|The missing person is #|Worker # aged 31 left home|The victim # lives in Thane',
'The recruiter was #|Contractor # arranged the work|# recruited the group|# offered them employment|The employer hired them through #|The job was arranged by #|# found a job for the worker',
'Informant # reported the matter|# filed the report|The statement came from #',
'Witness # saw the bus|# was a witness only|Driver # brought the vehicle',
'# denied hiring the group|# was not the recruiter|Possibly # offered a job|It was unclear if # hired them|# did not arrange work|Recruiter # was ruled out'],
['बेपत्ता व्यक्ती # वय २५|कामगार # हा ३० वर्षांचा आहे|# यांचा शोध सुरू आहे|हरवलेल्या व्यक्तीचे नाव # आहे',
'मुकादम # यांनी काम दिले|# यांनी कामावर घेतले|काम मिळवून देणारे # होते|कंत्राटदार # यांनी भरती केली|# यांनी नोकरी लावली|कामाची व्यवस्था # यांनी केली',
'फिर्यादी # यांनी सांगितले|जबाब देणारे # होते|# यांनी तक्रार केली',
'# हे साक्षीदार होते|चालक # होता|# यांनी साक्ष दिली',
'# यांनी काम दिले नाही|# हे मुकादम नव्हते|कदाचित # यांनी भरती केली|# यांनी काम दिल्याची खात्री नाही|# यांचा संबंध नाही'],
['लापता व्यक्ति # उम्र २६|मजदूर # की आयु 23 साल है|# की तलाश जारी है|गुमशुदा का नाम # है',
'ठेकेदार # ने काम दिया|# ने भर्ती की|# ने काम पर रखा|नौकरी दिलाने वाले # थे|# ने नौकरी दी|काम दिलाने का जिम्मा # का था',
'शिकायतकर्ता # थे|बयान # ने दिया|# ने रिपोर्ट दर्ज कराई',
'गवाह # ने बस देखी|# सिर्फ गवाह था|चालक का नाम # था',
'# ने काम नहीं दिया|शायद # ने भर्ती की|# ठेकेदार नहीं था|# ने काम देने से इनकार किया|# के बारे में पुष्टि नहीं हुई'],
['Bepatta vyakti # vay 25|Kamgar # ha 32 varshacha aahe|# yancha shodh suru aahe|Haravlela kamgar # aahe',
'Mukadam # yanni kaam dile|# yanni kamavar ghetle|# ne nokri lavli|Kantratdar # yanni bharti keli|Kaam milavun denare # hote',
'Firyadi # ahet|# yanni takrar keli|Jabab # yanni dila',
'# fakt sakshidar hote|Chalak # hota',
'# yanni kaam dile nahi|Kadachit # ne bharti keli|# mukadam navhta|# ne kaam dilay ka mahit nahi'],
['Lapata vyakti # umar 26|Mazdoor # ki umra 34 saal hai|Gumshuda ka naam # hai|# ki talash hai',
'Thekedar # ne kaam diya|# ne bharti ki|# ne naukri dilayi|# ne kaam par rakha|Naukri dene wale # the',
'Shikayatkarta # hai|# ne report darj karayi|Bayan # ne diya',
'# sirf gawah tha|Driver # tha',
'# ne kaam nahi diya|Shayad # ne bharti ki|# thekedar nahi tha|# ne inkar kiya']]
def generate():
    r=random.Random(127);rows=[]
    for g,lang in enumerate(patterns):
        latin=g not in (1,2)
        fn=('Amit Manoj Akash Kiran Neel Ravi Kavita Nisha Sagar Nitin' if latin else 'अमित मनोज आकाश किरण नील रवी कविता निशा सागर नितीन').split()
        sn=('Sen Pawar More Kale Desai Patil' if latin else 'सेन पवार मोरे काळे देसाई पाटील').split()
        for role,forms in enumerate(lang,1):
            for template in forms.split('|'):
                for a,b in r.sample([(x,y) for x in fn for y in sn],5):
                    start=len(words(template.split('#')[0]))
                    rows.append([template.replace('#',a+' '+b),start,role])
    return rows
def features(x):
    return torch.cat((x[:-1],x[1:],x.mean(0).expand(len(x)-1,-1)),1)
if __name__=='__main__':
    rows=generate();enc=Frozen()
    (D/'train.json').write_text(json.dumps(rows,ensure_ascii=False),encoding='utf8')
    X=[];Y=[]
    for j in range(0,len(rows),24):
        batch=rows[j:j+24]
        for (_,idx,role),x in zip(batch,encode(enc,[t for t,i,k in batch])):
            X.append(features(x));y=[0]*(len(x)-1);y[idx]=role;Y+=y
    torch.set_num_threads(4);torch.manual_seed(72)
    m=net(2304,len(roles));opt=torch.optim.AdamW(m.parameters(),lr=.0015)
    X=torch.cat(X);Y=torch.tensor(Y);weights=Y.bincount().float()**-.55
    for ep in range(16):
        for ix in torch.randperm(len(Y)).split(80):
            loss=nn.functional.cross_entropy(m(X[ix]),Y[ix],weight=weights)
            opt.zero_grad();loss.backward();opt.step()
    torch.save(m.state_dict(),D/'span.pt')
    print(len(rows),Y.bincount().tolist())
