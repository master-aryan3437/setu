"""Separately authored, fixed short narratives. Fields before | are never sent to either model.
Person:age:recruiter, comma-separated for multiple gold subjects. A dash means absent.
Use clean intended spellings for the two simulated OCR damage cases."""
samples="""en|positive|Meera Joshi:27:Deepa Kadam|The missing worker is Meera Joshi, aged 27. At the mill, Deepa Kadam recruited her. The bus driver was Lalit Rao.
en|positive|Farhan Shaikh:39:Arun Roy|An uncle came to report the disappearance. Farhan Shaikh is missing, age 39. Arun Roy offered him work.
en|positive|Priya Patil:22:Ashok Sane|Priya Patil, 22 years old, is missing. Witness Anita Bansal recalled the interview. A job was offered by Ashok Sane.
en|positive|Neha Bhosale:29:Jyoti Jadhav|The missing person Neha Bhosale is aged 29. Jyoti Jadhav signed her up for factory shifts.
en|negative|Vikas Bhat:31:-|Missing worker Vikas Bhat is 31 years old. Contractor Sanjay Roy did not hire him.
en|negative|Isha Sawant:33:-|Isha Sawant, aged 33, was reported missing. It is uncertain whether Dev Shah arranged the job.
en|negative|Rupa Mane:24:-|Victim Rupa Mane, age 24, was located. Contractor Vijay Desai was only a witness.
en|negative|-|The informant was Sheetal Rao. The recruiter, according to her, was Pavan Kale. No worker was named.
en|negative|Suhas Borkar:38:-|The missing person is Suhas Borkar, aged 38. The company denied that Rahul Wagh recruited him.
en|negative|Divya Naik:25:-|Missing worker Divya Naik is 25 years old. Anil Yadav allegedly offered a job. Nobody could verify it.
en|multiple|Usha Joshi:23:Karan Bhat,Lata Pal:32:Rekha Naik|Missing worker Usha Joshi, aged 23. Karan Bhat hired her. Missing worker Lata Pal, aged 32. Rekha Naik recruited her separately.
en|ocr|Alka Nair:26:Prem Patil|Alka Nair is missing, age 26. Contractor Prem Pat1l gave her work.
mr|positive|माया कदम:२६:मंदार शेट्टी|माया कदम या २६ वर्षांच्या महिलेचा शोध सुरू आहे. मंदार शेट्टी यांनी तिला नोकरी दिली. चालक रवी माने होता.
mr|positive|प्रकाश जोशी:३५:दिलीप वाघ|बेपत्ता कामगार प्रकाश जोशी याचे वय ३५ वर्षे. त्याला कामावर घेणारे दिलीप वाघ होते.
mr|positive|वैभव साळुंखे:३२:भारती शाह|वैभव साळुंखे हा ३२ वर्षांचा तरुण हरवला आहे. भारती शाह यांनी रोजंदारीचे काम मिळवून दिले.
mr|positive|राधा नाईक:२३:प्रीती जाधव|वय २३ असलेल्या राधा नाईक यांचा शोध घेण्यात आला. प्रीती जाधव यांनी कामासाठी नाव नोंदवले.
mr|negative|अमोल राऊत:२८:-|बेपत्ता व्यक्ती अमोल राऊत, वय २८. मुकादम सुनील पाटील यांनी भरती केल्याची पुष्टी झालेली नाही.
mr|negative|आशा भोसले:३०:-|कामगार आशा भोसले वय ३० आहे. कंत्राटदार मोहन शहा केवळ साक्षीदार होते.
mr|negative|सुमन पवार:३६:-|सुमन पवार या ३६ वर्षांच्या आहेत. कदाचित संदीप जोशी यांनी काम दिले असेल.
mr|negative|-|तक्रारदार सीमा देशमुख आल्या. मुकादम निलेश मोरे यांचे नाव सांगितले. कामगाराची ओळख झाली नाही.
mr|negative|प्रिया शिंदे:२५:-|बेपत्ता व्यक्ती प्रिया शिंदे वय २५. नितीन वाघ यांनी काम देण्यास नकार दिला.
mr|multiple|दीपा राणे:२१:-,उमा शहा:३२:-|कामगार दीपा राणे वय २१. बेपत्ता व्यक्ती उमा शहा वय ३२. मुकादम कोण हे स्पष्ट नाही.
hi|positive|सीमा राठौर:२७:सुनीता मेहता|लापता महिला सीमा राठौर की उम्र २७ साल है। सुनीता मेहता ने उसे नौकरी दिलाई। बस के चालक राज वर्मा थे।
hi|positive|गीता शर्मा:२८:आलोक सिंह|गीता शर्मा, आयु २८ वर्ष, लापता है। उसे काम पर रखने वाला आलोक सिंह था।
hi|positive|सौरभ यादव:३६:मीनल वर्मा|मजदूर सौरभ यादव उम्र ३६ वर्ष है। ठेकेदार मीनल वर्मा ने उसे कारखाने में भर्ती किया।
hi|positive|विनोद मिश्रा:३३:अरविंद पाल|परिवार विनोद मिश्रा को ढूंढ रहा था। उसकी आयु ३३ साल है। उसे काम दिलाने वाले का नाम अरविंद पाल है।
hi|negative|अजय राय:२२:-|लापता व्यक्ति अजय राय उम्र २२ वर्ष। ठेकेदार राजेश जैन ने उसे काम पर नहीं रखा।
hi|negative|रीमा वर्मा:२९:-|रीमा वर्मा की उम्र २९ साल है। शायद अक्षय देसाई ने नौकरी दी हो।
hi|negative|शिवम राव:३५:-|गुमशुदा शिवम राव उम्र ३५ है। ठेकेदार सुरेश राज ने केवल गवाही दी थी।
hi|negative|-|शिकायतकर्ता मोहित शर्मा है। कविता वर्मा ने भर्ती की थी। किसकी भर्ती हुई यह पता नहीं है।
hi|negative|रजत कुमार:२४:-|लापता व्यक्ति रजत कुमार उम्र २४। क्या अर्जुन चौधरी ने उसे नौकरी दी थी?
hi|ocr|अलका पाटील:३२:राजीव सिंह|अलका पाटील की उम्र ३२ साल है। ठेकेदार राजीव सिं८ ने उसे नौकरी दी।
mr-Latn|positive|Shreya Jagtap:25:Dilip Gawde|Bepatta mulgi Shreya Jagtap vay 25. Dilip Gawde yanni tila kamavar ghetle.
mr-Latn|positive|Milind Naik:36:Hemant Shah|Milind Naik vay 36 ha bepatta aahe. Mukadam Hemant Shah ne kaam dile.
mr-Latn|negative|Tanvi Jadhav:28:-|Tanvi Jadhav vay 28 bepatta aahe. Mukadam Rohit Kadam ne kaam dile nahi.
mr-Latn|negative|Nilesh Mane:34:-|Bepatta kamgar Nilesh Mane vay 34. Prasad Roy fakt sakshidar hota.
hi-Latn|positive|Ritu Sharma:26:Sonu Singh|Lapata mahila Ritu Sharma umar 26. Sonu Singh ne use naukri dilayi.
hi-Latn|positive|Mohan Das:31:Deepak Joshi|Mohan Das ki umra 31 saal hai. Thekedar Deepak Joshi ne kaam diya tha.
hi-Latn|negative|Asha Jain:29:-|Lapata vyakti Asha Jain umar 29. Shayad Rajat Roy ne bharti ki thi.
hi-Latn|negative|Manish Pal:33:-|Manish Pal ki umar 33 hai. Thekedar Rakesh Jain ne use kaam nahi diya."""
def cases():
    rows=[]
    for line in samples.splitlines():
        lang,group,keys,text=line.split('|')
        gold=[]
        for item in keys.split(','):
            if item=='-':continue
            name,age,hired=item.split(':')
            gold.append((name,'age',str(int(age))))
            if hired!='-':gold.append((name,'recruiter',hired))
        rows.append(dict(text=text,lang=lang,group=group,gold=gold))
    return rows
