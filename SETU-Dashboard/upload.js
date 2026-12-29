function uploadPanel(){
 if(!live)return '<div class="notice note">FIR upload is available in the live dashboard. Open Start SETU.cmd.</div>';
 return `<section class="stack" style="margin-bottom:18px">${bar('Import a fictional FIR',chip('Local processing','blue'))}
 <div class="pad"><p>Choose a single-person report. Review the source before replacing the form. Only submitted case details are saved.</p>
 <div class="formgrid"><label class="full">PDF, DOCX, UTF-8 TXT, PNG or JPG Â· 5 MB maximum Â· up to 8 PDF pages<input id="firFile" type="file" accept=".pdf,.txt,.docx,.jpg,.jpeg,.png"></label>
 <label>Document language<select id="firLanguage"><option value="auto">Auto detect</option><option value="mr">Marathi</option><option value="hi">Hindi</option><option value="en">English</option></select></label>
 <label>Extraction engine<select id="firEngine"><option value="rules">V0.1 Â· Labelled form</option><option value="v3">V0.3 Â· Narrative + role review</option><option value="xlmr">V0.2 Â· Narrative (XLM-R)</option></select></label>
 <label class="tick"><input type="checkbox" id="forceOCR"> Force OCR for PDF</label></div>
 <label class="tick stack"><input type="checkbox" id="firSafe"> This file contains only fictional adult data.</label>
 <div class="row stack"><button type="button" id="readFir" class="primary" onclick="readFir()">Extract details</button><span role="status" id="firMessage"></span></div>
 <div id="firPreview"></div></div></section>`
}
function clearDraft(){
 if(!$('firPreview'))return;
 delete $('firPreview').dataset.voice;
 $('complaint').dataset.pending='';
 $('firPreview').innerHTML='';$('firMessage').textContent='';$('firSafe').checked=false;$('firFile').value='';
}
async function readFir(excerpt=null,voiceValid=null){
 const original=$('firFile').files[0],file=excerpt?new File([excerpt],'excerpt.txt',{type:'text/plain'}):original, msg=$('firMessage'),box=$('firPreview'),trigger=$('readFir');
 if(!voiceValid)delete box.dataset.voice;
 box.innerHTML='';
 if(!file||!$('firSafe').checked){msg.textContent='Select a file and confirm fictional data first.';return}
 if(!file.size||file.size>5242880){msg.textContent='Choose a non-empty file up to 5 MB.';return}
 const kind=file.name.split('.').pop().toLowerCase(),language=$('firLanguage').value,force=$('forceOCR').checked;
 const engine=$('firEngine').value,narrative=engine==='xlmr';
 $('complaint').dataset.pending='yes';$('fiction').checked=false;
 const controls=[trigger,$('firFile'),$('firLanguage'),$('forceOCR'),$('firSafe'),$('firEngine')];
 controls.forEach(x=>x.disabled=true);msg.textContent='Reading locallyâ€¦ Scanned pages take longer.';
 try{
 const encoded=await new Promise((resolve,reject)=>{const r=new FileReader();r.onload=()=>resolve(r.result.split(',')[1]);r.onerror=reject;r.readAsDataURL(file)});
 const response=await fetch('/api/extract',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({kind,language,force,engine,narrative,synthetic:true,data:encoded})});
 const draft=await response.json();if(!response.ok)throw Error(draft.error||'Restart the live dashboard.');
 if(!box.isConnected||$('firFile').files[0]!==original)return;
 if(voiceValid){
   if(!voiceValid())return;
   draft.fields.statement=excerpt;draft.sources.statement=1;draft.language=language;
   draft.warnings.unshift('Reviewed voice transcript. Confirm each proposed field against the recording before applying.');
 }
 const pairs=Object.entries(draft.fields);
 const unfamiliar=['agency','recruiter','worksite','vehicle','pickup'].filter(k=>draft.fields[k]&&!rows.some(r=>r.incident[k]===draft.fields[k]));
 if(unfamiliar.length)draft.warnings.unshift('No exact register match for '+unfamiliar.join(', ')+'. These may be new or misread. Verify each with the original.');
 msg.textContent=(voiceValid?'Voice Â· ':excerpt?'Excerpt only Â· ':'')+pairs.length+' suggested fields Â· '+({mr:'Marathi',hi:'Hindi',en:'English'})[draft.language];
 box.innerHTML=draft.warnings.map(w=>'<div class="notice note">'+esc(w)+'</div>').join('')+
 '<div class="grid equal stack"><section class="pad"><b>Source text</b><div style="max-height:365px;overflow:auto;overflow-wrap:anywhere;white-space:pre-wrap;line-height:1.8;margin-top:12px">'+draft.text.split(/\r?\n/).map((l,i)=>'<div><span class="muted">'+(i+1)+' Â· </span>'+esc(l)+'</div>').join('')+'</div></section><section class="pad"><b>Suggested values</b><div style="max-height:365px;overflow:auto;overflow-wrap:anywhere">'+pairs.map(([k,v])=>field(title(k)+' Â· L'+draft.sources[k],v)).join('')+'</div></section></div>'+
 (pairs.length?'<p>Check the subject, journey date and exact wording. Unrecognised fields will be empty. Applying replaces any current entries below.</p><button type="button" class="primary" id="applyFir">Apply to editable form</button>':'');
 if(draft.entities){
 const roles={caller:'Informant',subject:'Reported person',other:'Other / excluded',filed:'Filing date',district:'Reporting district',date:'Journey date'};
 const names=e=>roles[e.role]||title(e.role);
 box.insertAdjacentHTML('beforeend','<section class="stack pad"><b>'+esc(draft.version||'V0.2')+' Â· Proposed relationships</b><p>Check the wording and identities. Each row connects the reported person to one detail. Nothing here is a verified link.</p>'+
 (draft.edges.map(e=>field(draft.entities[e.source].value+' â†’ '+names(draft.entities[e.target]),draft.entities[e.target].value)).join('')||'<p>No relationship passed both checks.</p>')+
 '<details class="stack"><summary>Entity roles Â· '+draft.entities.length+' mentions</summary>'+draft.entities.map(e=>field(names(e)+' Â· L'+e.line,e.value)).join('')+'</details>'+
 (draft.previous?'<details class="stack"><summary>Compare V0.2 Â· '+Object.keys(draft.previous).length+' suggestions</summary>'+Object.entries(draft.previous).map(([k,v])=>field(title(k),v)).join('')+'</details>':'')+
 '<details class="stack"><summary>Compare V0.1 Â· '+Object.keys(draft.baseline).length+' form fields</summary>'+Object.entries(draft.baseline).map(([k,v])=>field(title(k),v)).join('')+'</details></section>');
 }
 if(engine==='v3'&&!voiceValid){
 box.insertAdjacentHTML('beforeend','<details class="stack pad"><summary>Review one person or a shorter excerpt</summary><p>Select a complete passage below. Include denials and corrections. Check the whole report before using any result. Extract details above restores the full document.</p><textarea readonly id="sourcePassage" rows="6" style="width:100%"></textarea><button type="button" id="readSelection">Analyse selected passage</button></details>');
 const area=$('sourcePassage');area.value=draft.text;
 $('readSelection').onclick=()=>{const part=area.value.slice(area.selectionStart,area.selectionEnd).trim();if(part)readFir(part);else msg.textContent='Select a full passage in the text area first.'};
 }
 if(pairs.length)$('applyFir').onclick=()=>{
 if(busy||(voiceValid&&!voiceValid()))return;
 $('ocrVerify')?.remove();
 $('complaint').reset();populate({...draft.fields,language:draft.language});$('fiction').checked=false;
 $('complaint').dataset.pending='';
 if(draft.warnings.some(w=>w.startsWith('OCR used'))) $('fiction').closest('label').insertAdjacentHTML('beforebegin','<label class="tick notice note" id="ocrVerify"><input type="checkbox" required id="ocrChecked"> I compared names, identifiers, dates and wording with the original scan and corrected any errors.</label>');
 if(voiceValid){
   $('fiction').closest('label').insertAdjacentHTML('beforebegin','<label class="tick notice note" id="ocrVerify"><input type="checkbox" name="voiceReviewed" value="yes" required> I checked all final fields against the voice statement, including names, numbers and denials.</label>');
   const engine=document.createElement('input');engine.type='hidden';engine.name='voiceEngine';engine.value=$('voiceEngine').value;$('ocrVerify').append(engine);
   $('complaint').oninput=e=>{const c=$('complaint').elements.voiceReviewed;if(c&&e.target!==c&&e.target!==$('fiction'))c.checked=false};
 }
 $('progress').textContent='Review all imported values before submitting.';$('fields').scrollIntoView({block:'start'});
 };
 }catch(e){msg.textContent=e.message||'Unable to read the file.'}
 finally{controls.forEach(x=>x.disabled=false)}
}
function initUpload(){
 for(const id of ['firFile','firLanguage','forceOCR','firSafe','firEngine'])if($(id))$(id).onchange=()=>{
   delete $('firPreview').dataset.voice;
   if(id==='firFile')$('firSafe').checked=false;
   const pending=$('firFile').files.length>0;
   $('complaint').dataset.pending=pending?'yes':'';$('fiction').checked=false;
   $('firPreview').innerHTML='';$('firMessage').textContent=pending?'Extract and apply the selected document before submitting.':'';
 };
 if($('readFir'))$('readFir').insertAdjacentHTML('afterend',btn('Use manual form','clearDraft()'));
}
