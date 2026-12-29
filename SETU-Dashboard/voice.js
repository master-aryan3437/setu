function voiceCues(text,v5=false,v6=false){
 if(v6)text=text.replaceAll('नाहीनाही','नाही नाही').replaceAll('नाहीनाय','नाही नाय');
 const cues=new Set("नाही नाहीत नव्हता नव्हते नव्हती नको नये नाहीये नाहीच बिना नसल्याचे नसताना नाहीय नाहीं नहीं नही न मत ना नहींहै no not never neither nobody nothing without cannot".split(' '));
 if(v6){cues.delete('न');cues.delete('ना')}
 if(v6)for(const cue of 'नाई नाईत नाय नायी नाय् नाईये नाईए नाईएत नाईतं न्हवतं न्हवते न्हती न्हता न्हाई न्हाय नाहीए नाहीयेत नसलं नसल्यामुळं'.split(' '))cues.add(cue);
 if(v5)for(const cue of 'नका नकोच नयेच नव्हत नव्हतं नव्हतीस नव्हतो नव्हत्या नव्हे नसणे नसणेच नसता नसतात नसतील नसतीलच नसते नसतो नसला नसली नसले नसलेला नसलेली नसलेले नसलेल्या नसल्यामुळे नसल्यास नसून नसे नसेल नाहीतच'.split(' '))cues.add(cue);
 return (text.normalize('NFC').toLowerCase().replaceAll('’',"'").match(/[\p{L}\p{M}\p{N}']+/gu)||[]).filter(w=>cues.has(w)||w.endsWith("n't"));
}
function voiceLoop(text){
 return /(.{1,40}?)\1{4,}/u.test(text.normalize('NFC').replace(/\s+/gu,' '));
}
function voiceReferences(text,refs){
 const split=t=>t.normalize('NFC').toLowerCase().match(/[\p{L}\p{M}]+/gu)||[];
 const words=split(text);
 function near(a,b){
   if(a===b||Math.abs(a.length-b.length)>1||Math.min(a.length,b.length)<4)return false;
   let i=0;while(a[i]===b[i])i++;
   return a.slice(i+(a.length>=b.length?1:0))===b.slice(i+(b.length>=a.length?1:0));
 }
 return [...new Set(split(refs).flatMap(ref=>words.filter(w=>near(w,ref)).map(w=>w+' ≈ '+ref)))].slice(0,4);
}
function voicePanel(){
 return !live?'':`<section id="voicePanel" class="stack" style="margin-bottom:18px">
 ${bar('Voice statement',chip('V0.6 · Local CPU','blue'))}
 <div class="pad"><p>Single speaker only · up to 2 minutes and 10 MB. Audio stays local through immediate case review. Only submitted form details are saved.</p>
 <div class="formgrid"><label>Audio file<input type="file" accept="audio/*,.webm,.m4a" id="voiceFile"></label>
 <label>Transcription engine<select id="voiceEngine"><option value="v6">V0.6 · Hybrid + noise and speech variation</option><option value="v5">V0.5 · Hybrid + denial count (Marathi / Hindi)</option><option value="hybrid">V0.4 · Hybrid review (Marathi / Hindi)</option><option value="indic">V0.3 · IndicConformer (Marathi / Hindi)</option><option value="small2" selected>V0.2 · Small</option><option value="plain">V0.2 · Medium without hint</option><option value="v2">V0.2 · Medium with hint</option><option value="v1">V0.1 · Small baseline</option></select></label>
 <label>Spoken language<select id="voiceLang"><option value="auto">Auto detect</option><option value="mr">Marathi</option><option value="hi">Hindi</option><option value="en">English</option></select></label></div>
 <div class="notice note">For hybrid review, choose Marathi or Hindi explicitly. Compare every draft against the recording. For English use Whisper. Model text may omit denials. Manually check every denial or hold the passage.</div>
 <label class="stack">Optional spelling references · fictional names or places, one per line<textarea id="voiceNames" rows="2" maxlength="500" placeholder="For comparison only. Never added to the transcript."></textarea></label>
 <p class="muted">Select the spoken language. Hints on Small and Medium may add words not heard in the recording. Auto detect omits hints. Use one speaker per clip. Hybrid review requires both IndicConformer and Whisper Medium. It takes longer than single-model review. Baseline uses the original decoder with the same review requirements.</p>
 <label class="tick stack"><input type="checkbox" id="voiceConsent"> I have permission to use this fictional adult statement.</label>
 <div class="row stack" style="flex-wrap:wrap"><button id="voiceRecord" type="button">Record microphone</button>
 <button class="primary" type="button" id="voiceRun">Transcribe locally</button><button type="button" id="voiceClear">Discard audio</button></div>
 <p role="status" id="voiceInfo"></p><audio id="voiceAudio" controls style="width:100%;display:none"></audio><div id="voiceDraft"></div></div></section>`
}
let releaseVoice=()=>{};
function invalidateVoiceApproval(){
 const review=$('complaint')?.elements.voiceReviewed;
 if(!review)return;
 const warning='The recording or transcript changed. Verify and apply it again, or clear the imported form.';
 review.checked=false;
 review.setCustomValidity(warning);
 $('fiction').checked=false;
 $('progress').textContent=warning;
 if(!$('clearVoiceFields')){
   const button=document.createElement('button');button.type='button';button.id='clearVoiceFields';
   button.textContent='Clear imported form';
   button.onclick=e=>{
     e.preventDefault();
     if(busy)return;
     $('complaint').reset();$('ocrVerify').remove();clearDraft();
     $('progress').textContent='Form cleared. Review the new recording or enter details manually.';
   };
   $('ocrVerify').append(button);
 }
}
function initVoice(){
 const panel=$('voicePanel');if(!panel)return;
 const engine=$('voiceEngine'),file=$('voiceFile'),lang=$('voiceLang'),consent=$('voiceConsent'),audio=$('voiceAudio'),draft=$('voiceDraft'),info=$('voiceInfo'),record=$('voiceRecord'),run=$('voiceRun');
 let clip,url,rec,timer,revision=0;
 const invalidate=()=>{
   pendingRecording=null;revision++;draft.replaceChildren();info.textContent='';audio.ontimeupdate=null;
   if($('firPreview')?.dataset.voice){clearDraft();delete $('firPreview').dataset.voice}
   invalidateVoiceApproval();
 };
 function stop(){
   clearInterval(timer);
   if(rec?.state==='recording')rec.stop();
   rec?.stream.getTracks().forEach(t=>t.stop());rec=null;
   engine.disabled=file.disabled=lang.disabled=run.disabled=consent.disabled=false;record.textContent='Record microphone';
 }
 function select(blob){
   invalidate();audio.pause();audio.removeAttribute('src');audio.style.display='none';
   if(url)URL.revokeObjectURL(url);clip=null;
   if(!blob)return;
   if(!blob.size||blob.size>10485760){info.textContent='Choose a non-empty recording up to 10 MB.';return}
   clip=blob;audio.src=url=URL.createObjectURL(blob);audio.style.display='block';
   info.textContent='Ready for local transcription.';
 }
 releaseVoice=()=>{stop();select(null);file.value='';consent.checked=false;$('voiceNames').value=''};
 const observer=new MutationObserver(()=>{if(!panel.isConnected){observer.disconnect();window.removeEventListener("pagehide",stop);stop();pendingRecording=null;clip=null;if(url)URL.revokeObjectURL(url);audio.pause();revision++}});
 observer.observe(document.body,{childList:true,subtree:true});
 window.addEventListener('pagehide',stop,{once:true});
 file.onchange=()=>{select(file.files[0]);consent.checked=false};
 $('voiceNames').oninput=engine.onchange=lang.onchange=consent.onchange=invalidate;
 $('voiceClear').onclick=()=>{releaseVoice();record.disabled=run.disabled=false};
 record.onclick=async()=>{
   if(rec){stop();return}
   if(!consent.checked){info.textContent='Confirm permission before recording.';return}
   file.value='';select(null);const id=revision;record.disabled=true;
   let stream;
   try{
     stream=await navigator.mediaDevices.getUserMedia({audio:true});
     if(id!==revision||!panel.isConnected){stream.getTracks().forEach(t=>t.stop());return}
     const chunks=[],r=rec=new MediaRecorder(stream);
     r.ondataavailable=e=>chunks.push(e.data);
     r.onstop=()=>{if(id===revision&&panel.isConnected)select(new Blob(chunks,{type:r.mimeType}))};
     r.start();record.textContent='Stop recording';engine.disabled=file.disabled=lang.disabled=run.disabled=consent.disabled=true;
     let seconds=0; info.textContent='Recording…';
     timer=setInterval(()=>{info.textContent='Recording · '+(++seconds)+' s';if(seconds>=119)stop()},1000);
   }catch{stream?.getTracks().forEach(t=>t.stop());stop();info.textContent='Microphone unavailable. Check browser permission or upload a file.'}
   finally{record.disabled=false}
 };
 const stamp=t=>Math.floor(t/60)+':'+String(Math.floor(t%60)).padStart(2,'0');
 function play(a,b){
   audio.currentTime=a;audio.ontimeupdate=()=>{if(audio.currentTime>=b+.16){audio.pause();audio.ontimeupdate=null}};
   audio.play().catch(()=>info.textContent='Playback unavailable. Try WAV in Chrome or Edge.');
 }
 run.onclick=async()=>{
   if(['indic','hybrid','v5','v6'].includes(engine.value)&&!['mr','hi'].includes(lang.value)){info.textContent='Choose Marathi or Hindi for this engine, or use Whisper for automatic detection.';return}
   if(clip&&audio.error){info.textContent='This browser cannot play the source for review. Use WAV or MP3.';return}
   if(!clip||!consent.checked){info.textContent='Choose audio and confirm permission first.';return}
   invalidate();const id=revision;run.disabled=record.disabled=true;info.textContent='Transcribing locally… This may take a few minutes.';
   try{
     const data=await new Promise((ok,no)=>{let r=new FileReader();r.onload=()=>ok(r.result.split(',')[1]);r.onerror=no;r.readAsDataURL(clip)});
     if(id!==revision)return;
     const res=await fetch('/api/voice',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({data,engine:engine.value,language:lang.value,synthetic:true,consent:true})});
     const result=await res.json();if(id!==revision||!panel.isConnected)return;
     if(!res.ok)throw Error(result.error);
     info.textContent=({mr:'Marathi',hi:'Hindi',en:'English'})[result.language]+(result.uncertain?' · Uncertain language. Select it manually and retry.':' · Review every passage. Timestamps are approximate.');
     if(result.uncertain)return;
     if(result.language!=='en')draft.innerHTML='<div class="notice note">Experimental transcription. Synthetic Marathi and Hindi tests produced incorrect words, including distorted denials. Check every word or discard the recording and enter the statement manually.</div>';
     result.segments.forEach(s=>{
       const section=document.createElement('section');section.className='stack pad';
       section.innerHTML='<button type="button">▶ '+stamp(s.start)+' – '+stamp(s.end)+'</button> '+(s.check?chip('Check wording','amber'):'')+'<p></p><textarea rows="2" style="width:100%" aria-label="Correct passage"></textarea><label class="tick"><input type="checkbox"> I checked this passage against the recording.</label>';
       section.querySelector('button').onclick=()=>play(s.start,s.end);
       const area=section.querySelector('textarea');area.value=s.text;
       let resolved=null;const v6=result.engine==='v6',v5=v6||result.engine==='v5';
       if(s.comparison){
          const issues=[...s.comparison.issues];
          if(v6&&!issues.some(x=>x.startsWith('ambiguous particle'))&&[s.text,s.alternative,s.unpadded,s.filtered].some(t=>/(?:^|\s)(?:न|ना)(?:[।.!?,\s]|$)/u.test(t)))issues.push('ambiguous particle · check न / ना in context');
          const norm=t=>t.normalize('NFC').toLowerCase().replace(/[^\p{L}\p{M}\p{N}]+/gu,' ').trim();
          const has=(t,ref)=>(' '+norm(t)+' ').includes(' '+norm(ref)+' ');
          const refs=$('voiceNames').value.split(/\r?\n/).map(norm).filter(Boolean);
          if(refs.some(ref=>has(s.text,ref)!==has(s.alternative,ref)||(v5&&has(s.text,ref)!==has(s.unpadded,ref))||(v6&&has(s.text,ref)!==has(s.filtered,ref))))issues.push('reference spelling');
          const panel=document.createElement('div');
          const heading=document.createElement('div');heading.className='notice note';
          heading.textContent=issues.length?'Review disagreement · '+issues.join(' · '):'No tracked conflict detected. Check for omissions in both drafts.';
          panel.append(heading);
          const grid=document.createElement('div');grid.style.cssText='display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,240px),1fr));gap:12px';
          const drafts=[['IndicConformer · original',s.text],['Whisper Medium · second reading',s.alternative]];
          if(v5)drafts.push(['IndicConformer · no padding',s.unpadded]);
          if(v6)drafts.push(['IndicConformer · noise reduced',s.filtered]);
          for(const [name,text] of drafts){
             const box=document.createElement('div');box.className='stack pad';box.style.overflowWrap='anywhere';
             const h=document.createElement('b');h.textContent=name;box.append(h);
             const line=document.createElement('p');line.textContent=text||'No transcript';box.append(line);
             const hint=document.createElement('small');hint.textContent='Negative words · '+(voiceCues(text,v5,v6).join(', ')||'none recognized');box.append(hint);grid.append(box);
          }
          panel.append(grid);
          const caption=document.createElement('p');caption.textContent=v6?'Use the original audio. Check regional forms, repetitions and corrections. Do not count standalone न or ना in the cue total. Filtering may remove words. Three readings use the same model.':'Correct the draft below from the recording. Neither reading is verified.';panel.append(caption);area.before(panel);
          if(issues.length){
             const review=document.createElement('label');review.className='tick notice note';
             resolved=document.createElement('input');resolved.type='checkbox';resolved.className='resolved';resolved.disabled=true;
             review.append(resolved,' I replayed the audio and resolved the flagged differences in the draft.');section.append(review);
          }
       }
       for(const w of s.words){
          const b=document.createElement('button');b.type='button';b.className='link';b.textContent=w.text;b.title='Replay '+stamp(w.start);
          if(w.cue){b.style.background='#fff2b6';b.style.color='#603600';b.title='Replay possible negation'}
          if(w.low)b.style.textDecoration='underline dotted';
          b.onclick=()=>play(w.start,w.end);section.querySelector('p').append(b,' ');
       }
       if(result.engine){
          const note=document.createElement('p');note.className='notice note';
          const listen=document.createElement('button');listen.type='button';listen.textContent='Replay to check wording';
          listen.onclick=()=>play(Math.max(0,s.start-.5),s.end+.45);
          const label=document.createElement('label');label.textContent='What did you hear in this passage?';
          const choice=document.createElement('select');choice.className='polarity';
          for(const [key,text] of [['','Select after listening'],['yes','Negative wording present'],['no','No negative wording'],['unsure','Unclear · hold for review']])choice.add(new Option(text,key));
          label.append(choice);area.after(note,listen,label);
          const count=document.createElement('input');
          if(v5){
             count.type='number';count.min=1;count.step=1;count.className='denialCount';
             const caption=document.createElement('label');caption.textContent=v6?'Count clear negative words including repetitions. Review standalone न and ना separately. Hold the passage if unsure.':'How many negative words did you hear? Count each occurrence. If unsure, hold the passage.';caption.append(count);caption.hidden=true;label.after(caption);
          }
          const verify=()=>{
             const hits=voiceCues(area.value,v5,v6);
             const loop=voiceLoop(area.value);
             const fragment=['indic','hybrid','v5','v6'].includes(result.engine)&&/(?:^|\s)न[।.!?\s]*$/u.test(area.value);
             const needCount=v5&&choice.value==='yes';
             if(v5)count.parentElement.hidden=!needCount;
             const mismatch=needCount&&Number(count.value)!==hits.length;
             const conflict=mismatch||choice.value==='yes'&&!hits.length||choice.value==='no'&&hits.length;
             const near=voiceReferences(area.value,'नाही नाहीत नव्हती नहीं').filter(x=>!voiceCues(x.split(' ')[0]).length);
             const refs=voiceReferences(area.value,$('voiceNames').value);
             const places=(s.places||[]).map(([w,p])=>w+' ≈ '+p).join(', ');
             note.textContent=(v5?'Draft cue count · '+hits.length+'. ':'')+(hits.length?'Possible negation · '+hits.join(', '):'No familiar negative word detected. A denial may be missing.')+
               (places?' Check possible place spelling against the recording: '+places+'.':'')+
               (near.length?' Replay similar spellings: '+near.join(', ')+'. Similar spelling alone does not establish a denial.':'')+
               (refs.length?' Compare spelling only: '+refs.join(', ')+'. Never infer identity from this hint.':'')+
               (fragment?' Incomplete negative word at the end. Replay and correct it or hold the statement.':'')+
               (loop?' Repeated text detected. Replay and correct it or discard the clip.':'')+
               (conflict?' Wording conflicts with your selection. Correct the passage or hold it.':'');
             const check=section.querySelector('input[type=checkbox]');check.checked=false;
             check.disabled=!area.value.trim()||!choice.value||choice.value==='unsure'||loop||fragment||!!conflict;
             if(resolved){resolved.checked=false;resolved.disabled=check.disabled}
          };
          count.oninput=verify;choice.onchange=()=>{count.value='';verify();$('voiceVerified').checked=false};area.oninput=()=>{choice.value='';count.value='';verify()};verify();
       }else area.oninput=()=>section.querySelector('input').checked=false;
       draft.append(section);
     });
     draft.insertAdjacentHTML('beforeend','<p>Replay each passage. IndicConformer uses clip intervals. Whisper also offers word playback with dotted underlines for lower confidence. Verify names, numbers, locations, wages and denials. Do not combine speakers or omit context.</p><label class="tick"><input type="checkbox" id="voiceVerified"> I verified the speaker, language, identifiers and allegations including negations.</label><button class="primary stack" type="button" id="voiceApply">Extract verified text · V0.3</button>');
     draft.oninput=e=>{
       if(e.target.id!=='voiceVerified')$('voiceVerified').checked=false;
       if($('complaint')?.elements.voiceReviewed){invalidateVoiceApproval();pendingRecording=null}
       if($('firPreview').dataset.voice){clearDraft();delete $('firPreview').dataset.voice}
     };
     $('voiceApply').onclick=async()=>{
       if(draft.querySelector('input[type=checkbox]:not(:checked)')||!consent.checked){info.textContent='Complete all review checks first.';info.scrollIntoView();return}
       const parts=[...draft.querySelectorAll('textarea')].map(a=>a.value.trim()),text=parts.join(' ');
       if(parts.includes('')||text.length>1200){info.textContent='Use complete passages totalling 1–1200 characters. Try a shorter recording.';info.scrollIntoView();return}
       if($('readFir').disabled)return;
       $('firFile').value='';$('firLanguage').value=result.language;$('firEngine').value='v3';$('firSafe').checked=true;
       $('firPreview').dataset.voice='yes';
       $('firMessage').scrollIntoView({block:'center'});
       pendingRecording={text,clip,parts:result.segments.map((s,i)=>({start:s.start,end:s.end,time:stamp(s.start)+' – '+stamp(s.end),text:parts[i]}))};
       await readFir(text,()=>id===revision&&panel.isConnected&&!!$('firPreview').dataset.voice);
     };
   }catch(e){if(id===revision)info.textContent=e instanceof TypeError?'Local connection interrupted. Keep the laptop awake, check the SETU server and retry transcription.':e.message}
   finally{run.disabled=record.disabled=false}
 };
}
let pendingRecording=null,caseRecording=null;
function voiceEvidence(row){
 const v=caseRecording;
 if(!v||v.id!==row.id)return '';
 return '<details class="stack"><summary>Replay reviewed passages · session only</summary><p>Check the whole statement. Indicators are scored across the full text. Audio clears when you leave this case.</p><audio controls style="width:100%" id="sourceAudio" src="'+esc(v.url)+'"></audio>'+
 v.parts.map((part,i)=>'<p><button type="button" onclick="playEvidence('+i+')">▶ '+esc(part.time)+'</button> '+esc(part.text)+'</p>').join('')+'</details>';
}
function playEvidence(i){
 const audio=$('sourceAudio'),part=caseRecording.parts[i];
 audio.currentTime=part.start;
 audio.ontimeupdate=()=>{if(audio.currentTime>=part.end+.15){audio.pause();audio.ontimeupdate=null}};
 audio.play().catch(()=>toast('Playback unavailable in this browser.'));
}
function openVoiceSource(row){
 if(row.voice&&pendingRecording&&pendingRecording.text===row.statement){
   caseRecording={id:row.id,url:URL.createObjectURL(pendingRecording.clip),parts:pendingRecording.parts};
 }
 pendingRecording=null;
}
