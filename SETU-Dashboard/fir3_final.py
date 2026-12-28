"""Final authored evaluation. Do not tune on these examples."""
from fir3_eval import evaluate
examples="""en|positive|Rita Rao:28:Amar Shah|The missing person is Rita Rao, aged 28. Her cousin spoke to us. Amar Shah arranged the job at the warehouse.
en|positive|Samir Pal:36:Venu Kumar|Family members are searching for Samir Pal, age 36. The recruitment was handled by Venu Kumar.
en|positive|Rohan Jagtap:40:Tanvi Rane|Rohan Jagtap is missing, aged 40. He was put on the factory payroll by Tanvi Rane.
en|negative|Asha Malik:29:-|Worker Asha Malik, aged 29, is missing. Ramesh Das did not recruit her despite an earlier claim.
en|negative|Kabir Seth:24:-|Missing worker Kabir Seth is 24 years old. It remains unclear whether agent Vivek Soni offered the job.
en|negative|Jay Shah:26:-|The victim Jay Shah was aged 26. Contractor Raj Mane was a witness to the journey.
en|negative|-|Shivani Rao lodged a complaint. Contractor Anand Pal hired workers. Their names were absent from the record.
en|negative|Jaya Roy:33:-|The missing person Jaya Roy is 33 years old. Deepa Seth recruited her, according to a rumour.
en|multiple|Meena Shah:27:Ram Ghosh,Anita Pal:31:Manu Shah|Missing worker Meena Shah, age 27. Ram Ghosh gave her a job. Missing worker Anita Pal, age 31. Manu Shah recruited her.
en|ocr|Rajani Sane:34:Jayesh Pal|The missing person Rajani Sane is aged 34. The contractor was Jayesh Pa1.
mr|positive|रचना गायकवाड:३१:शरद जोशी|हरवलेल्या रचना गायकवाड यांचे वय ३१ आहे. शरद जोशी यांनी त्यांना दुकानात काम दिले.
mr|positive|दत्तात्रय काळे:४०:नंदा पाटील|दत्तात्रय काळे वय ४० बेपत्ता आहेत. नंदा पाटील यांनी कामासाठी भरती केली. चालक मनोज कदम होता.
mr|positive|राणी भोसले:२८:सचिन शिंदे|राणी भोसले या २८ वर्षांच्या कामगाराचा शोध चालू आहे. सचिन शिंदे यांनी त्यांना कारखान्यात रुजू केले.
mr|negative|शैला जाधव:३७:-|बेपत्ता व्यक्ती शैला जाधव वय ३७. मुकादम योगेश शाह यांनी त्यांना कामावर घेतले नव्हते.
mr|negative|कैलास माने:२९:-|कैलास माने वय २९ सापडले. सुरेश शहा यांनी भरती केली असावी असे वाटते.
mr|negative|लीला काळे:४२:-|लीला काळे वय ४२ हरवल्या आहेत. कंत्राटदार मयूर कदम हा साक्षीदार आहे.
mr|negative|-|माधुरी जोशी यांनी तक्रार दिली. मुकादम विकास पवार यांनी मजूर घेतले पण त्यांची नावे उपलब्ध नाहीत.
mr|multiple|सचिन राणे:३४:-,विनय शहा:२७:-|सचिन राणे वय ३४ हरवले. विनय शहा वय २७ बेपत्ता आहेत. दोघांचा शोध चालू आहे.
mr|ocr|सागर कदम:२९:राजन पाटील|बेपत्ता व्यक्ती सागर कदम वय २९. मुकादम राजन पाटी७ यांनी भरती केली.
hi|positive|पिंकी गुप्ता:२३:किरण चौधरी|लापता पिंकी गुप्ता की आयु २३ वर्ष है। किरण चौधरी ने काम दिलाया। राकेश राव ने गवाही दी।
hi|positive|सुमित शाह:३५:नवीन जैन|परिवार सुमित शाह की तलाश कर रहा है। उम्र ३५ वर्ष है। नवीन जैन ने उसे काम पर रखा था।
hi|positive|रेखा पटेल:२९:अनीता वर्मा|रेखा पटेल उम्र २९ लापता है। उसे फैक्ट्री में लगाने वाली अनीता वर्मा थी।
hi|negative|मोहन पाल:४१:-|लापता व्यक्ति मोहन पाल उम्र ४१ साल। नौकरी देने वाले रतन सिंह नहीं थे।
hi|negative|दीपक दास:२६:-|गुमशुदा दीपक दास की उम्र २६ साल है। हो सकता है कि राजीव शाह ने भर्ती की हो।
hi|negative|रीना चौहान:३६:-|मजदूर रीना चौहान उम्र ३६ है। ठेकेदार जयेश जोशी का नाम गवाह के रूप में आया।
hi|negative|-|संदेश देने वाले का नाम आशीष पाल था। महेश शर्मा ने मजदूरों को नौकरी दी। मजदूरों का नाम मालूम नहीं है।
hi|ocr|दिव्या सिंह:२१:राम शर्मा|लापता व्यक्ति दिव्या सिंह उम्र २१। ठेकेदार राम शर्१मा ने नौकरी दिलाई।
mr-Latn|positive|Rashmi Sane:32:Kunal Jadhav|Rashmi Sane vay 32 haravli aahe. Kunal Jadhav yanni kaam dile hote.
mr-Latn|positive|Dinesh Raut:27:Sumit Bhat|Bepatta manus Dinesh Raut vay 27. Mukadam Sumit Bhat yanni tyala kaamavar ghetle.
mr-Latn|negative|Devika Soni:38:-|Devika Soni vay 38 bepatta aahe. Arun Naik ne bharti keli navhti.
mr-Latn|negative|Uma Mane:29:-|Bepatta mahila Uma Mane vay 29. Mukadam Lalit Shah yanni nokri dili ka he mahit nahi.
hi-Latn|positive|Nitin Ghosh:30:Pravin Rai|Nitin Ghosh ki umar 30 saal hai. Pravin Rai ne naukri di thi.
hi-Latn|positive|Sejal Roy:28:Kamal Dube|Lapata ladki Sejal Roy umar 28. Thekedar Kamal Dube ne usko kaam diya tha.
hi-Latn|negative|Bina Sharma:42:-|Bina Sharma ki umar 42 saal hai. Rajesh Joshi ne bharti nahi ki.
hi-Latn|negative|Arpit Jain:25:-|Lapata aadmi Arpit Jain umar 25. Sunil Das ne shayad job dilayi thi."""
def cases():
    rows=[]
    for line in examples.splitlines():
        lang,group,keys,text=line.split('|')
        gold=[]
        for item in keys.split(','):
            if item=='-':continue
            name,age,hired=item.split(':')
            gold.append((name,'age',str(int(age))))
            if hired!='-':gold.append((name,'recruiter',hired))
        rows.append(dict(text=text,lang=lang,group=group,gold=gold))
    return rows
if __name__=='__main__':evaluate('final',cases())
