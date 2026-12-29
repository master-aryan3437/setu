function linkList(a){
 return a.length?table(['Agency pair','Shared resources','Sources','Weight','Queue',''],a.map(v=>tr(netGo(v),['<span class="mono">'+esc(v.a)+' ↔ '+esc(v.b)+'</span>',v.tokens.map(t=>title(t[0])).join(' · '),v.source_counts.join(' / '),v.score.toFixed(2),chip(title(v.queue),v.queue==='primary'?'':'grey'),ico('arrow')])).join('')):empty('No observed agency links in this view.')
}
function networks(){
 const a=links.filter(v=>v.queue===netQueue&&(!agencyTerm||[v.a,v.b].some(k=>k.toLowerCase().includes(agencyTerm.toLowerCase()))));
 return head('Network explorer','Review direct links and supporting reports. A shared resource alone is insufficient.')+tabs(['primary','secondary','held'].map(k=>[k,(k==='held'?'Held back':title(k))+' · '+links.filter(v=>v.queue===k).length]),netQueue,'netQueue')+'<section>'+bar(a.length+' agency pairs','<input aria-label="Search agency" style="max-width:280px" placeholder="Agency ID · press Enter" value="'+esc(agencyTerm)+'" onkeydown="if(event.key===\'Enter\'){agencyTerm=this.value.trim();offset=0;draw()}">')+paging(a,linkList)+'</section>'
}
function network(){
 const v=links[Number(focusId)];if(!v)return empty('No active proposal.');
 const sources=v.support.map(fromID).sort((a,b)=>String(a.incident.date).localeCompare(String(b.incident.date)));
 const more=links.filter(t=>t!==v&&t.review&&[v.a,v.b].some(a=>[t.a,t.b].includes(a)));
 const all=rows.filter(r=>[v.a,v.b].includes(xyz(r).agency));
 return head('Agency link review',esc(v.a)+' ↔ '+esc(v.b),btn('Map evidence',"mapScope('network',"+links.indexOf(v)+")",'','pin')+btn('Network explorer',"go('networks')")+exportBtn())+'<div class="notice '+(v.review?'':'note')+'">'+chip(title(v.queue))+' &nbsp; '+esc(v.reason)+(v.queue==='secondary'?' · Fewer than two supporting sources on one side.':'')+'</div><div class="grid"><section class="graphcard">'+bar('Observed connections',chip(v.tokens.length+' resource types','blue'))+graphView(v)+'</section><section>'+bar('Review weight',chip(v.score.toFixed(2)))+'<div class="pad">'+field('Shared resources',v.resource)+field('Evidence',v.evidence)+field('Route and timing',v.context)+field('Closest trips',v.days==null?'Unknown':v.days+' days apart')+field('Same community',v.community?'Yes':'No')+field('Recurring episodes',v.recurring?'Yes':'No')+field('Estimated sources',v.source_counts.join(' / '))+'<small>Weights are rule contributions, not probabilities. V0.2 also checks source independence and recurrence.</small></div></section></div><section>'+bar('Evidence trail',chip('Report dates'))+(sources.map(r=>'<button class="item" onclick="'+caseGo(r.id)+'"><div style="width:120px">'+esc(r.district)+'<small>'+when(xyz(r).date)+'</small></div><div style="flex:1" class="wrap">'+esc(r.statement)+'<small>'+esc(xyz(r).agency)+' · '+esc(r.id)+'</small></div>'+ico('arrow')+'</button>').join('')||empty('No qualifying evidence sequence.'))+'</section><section class="stack pad"><details><summary>All '+all.length+' agency reports</summary>'+reportTable(all)+'</details><details><summary>Resource weights</summary>'+v.tokens.map(([k,id,n,w])=>field(id+' · '+n+' agencies',w)).join('')+'</details><details><summary>Other direct proposals ('+more.length+')</summary>'+linkList(more)+'</details></section>'+reviewBox()
}
function evidenceCard(r){
 const e=data.scores[r.statement],s=e.high_recall;
 return '<section>'+bar('Exploitation evidence',chip(title(e.assertion),e.assertion==='AFFIRMED'?'orange':'grey'))+'<div class="pad"><div class="eyebrow">'+(r.voice?'Reviewed voice statement · ':'Reported statement · ')+''+esc(r.language)+'</div><blockquote>'+esc(r.statement)+'</blockquote>'+voiceEvidence(r)+(data.screen[r.id]==='check wording'?'<div class="notice note">Check the original wording. Any model flags below are excluded from the graph’s supporting evidence.</div>':'')+s.review.map(t=>field(title(t),s.scores[t].toFixed(3))+'<div class="meter"><div style="width:'+s.scores[t]*100+'%"></div></div>').join('')+(!s.review.length?'<p>No indicators crossed the high-recall threshold. Review the statement independently.</p>':'')+field('Graph screening',title(data.screen[r.id]))+'<details><summary>Compare all 12 evidence scores</summary>'+table(['Category','High recall','Balanced'],Object.entries(s.scores).map(([k,v])=>'<tr><td>'+title(k)+'</td><td>'+v.toFixed(3)+(s.review.includes(k)?' •':'')+'</td><td>'+e.balanced.scores[k].toFixed(3)+(e.balanced.review.includes(k)?' •':'')+'</td></tr>').join(''))+'<small>• Model flag. Scores measure text signals, not the probability of trafficking.</small></details></div></section>'
}
function related(r){return links.filter(v=>[v.a,v.b].includes(r.incident.agency))}
function dossier(){
 const r=fromID(focusId);if(!r)return empty('Report unavailable.');
 const all=related(r),proposed=all.filter(v=>v.review),support=proposed.filter(v=>v.support.includes(r.id));
 return head(esc(nameOf(r)),esc(r.id)+' · '+esc(r.district)+' · '+when(xyz(r).date),btn('Map report',"mapScope('case','"+r.id+"')",'','pin')+btn('Use as follow-up',"prefill='"+r.id+"';go('intake')")+exportBtn())+
 (notification?'<div class="notice">'+esc(notification)+'</div>':'')+'<div class="grid equal">'+evidenceCard(r)+'<section>'+bar('Structured case details',chip('Synthetic','grey'))+'<div class="pad">'+field('Relative',r.person.relative)+field('Age',r.person.age)+field('Home district',r.person.home)+field('Route',(xyz(r).origin||'Unknown')+' → '+(xyz(r).destination||'Unknown'))+field('Agency',xyz(r).agency)+locationInfo(r)+field('Work sector',xyz(r).sector)+'<details><summary>Identity and transport details</summary>'+['mark','contact'].map(k=>field(title(k),r.person[k])).join('')+['pickup','vehicle','worksite','recruiter'].map(k=>field(title(k),xyz(r)[k])).join('')+'</details></div></section></div><div class="grid equal">'+matchSummary('person',r)+matchSummary('incident',r)+'</div><section>'+bar('Agency context',chip(proposed.length+' proposals'))+'<div class="pad"><p>'+(!r.incident.agency?'No agency supplied.':support.length?'This report is in the evidence trail for '+support.length+' proposed link(s).':'This report is not part of a displayed three-report evidence trail. Any related proposals below concern the agency.')+'</p>'+proposed.map(v=>btn(esc(short(v.a)+' ↔ '+short(v.b))+' · '+(v.support.includes(r.id)?'Evidence trail':'Agency context'),netGo(v),'','network')).join(' ')+'<details><summary>Held-back connections ('+(all.length-proposed.length)+')</summary>'+linkList(all.filter(v=>!v.review))+'</details></div></section>'+reviewBox()
}
function current(){
 if(page==='network'){const v=links[+focusId];return [v.a+'|'+v.b,v.a+' ↔ '+v.b]}
 if(page==='pair')return [focusId,focusId.split('|').slice(1).join(' ↔ ')]
 return [focusId,focusId+' · '+nameOf(fromID(focusId))]
}
function reviewBox(){
 const [key]=current(),r=log[key]||{};
 return '<section class="stack">'+bar('Human review',chip('Local notes','grey'))+'<div class="pad"><label>Disposition<select id="decision">'+options(['Pending','Needs corroboration','Retain for review','Dismiss suggestion'],r.decision)+'</select></label><label class="stack">Review notes<textarea id="notes" maxlength="1200" rows="3" placeholder="Record uncertainties and checks to follow up.">'+esc(r.notes||'')+'</textarea></label><div class="row stack">'+btn('Save review','saveReview()','primary','check')+'<small>Stored in this browser. No record is merged or transmitted.</small></div></div></section>'
}
function saveReview(){
 const [key,label]=current();
 log[key]={key,label,page,decision:$('decision').value,notes:$('notes').value,time:new Date().toISOString()};
 try{localStorage.setItem('setu.demo.review.v1',JSON.stringify(log));toast('Saved to review log.')}catch{toast('Browser storage unavailable. Review stays in this tab.')}
}
function reviewOpen(j){
 const r=sortedLog()[j],id=r.page==='network'?String(links.findIndex(v=>v.a+'|'+v.b===r.key)):r.key;
 if(id==='-1'||r.page==='case'&&!fromID(id))return toast('The saved record is outside this session.');
 go(r.page,id)
}
function sortedLog(){return Object.values(log).sort((a,b)=>b.time.localeCompare(a.time))}
function reviews(){
 return head('Review log','Saved in this browser on this device. No review changes the model output.',btn('Export log',"download('SETU-reviews',sortedLog())",'','download'))+(sortedLog().map((r,i)=>'<section class="stack pad"><div class="bar"><b class="wrap">'+esc(r.label)+'</b>'+chip(r.decision)+' '+link('Open →','reviewOpen('+i+')')+'</div><p class="wrap">'+esc(r.notes)+'</p><small>'+esc(new Date(r.time).toLocaleString())+'</small></section>').join('')||empty('No saved reviews yet. Open a report, match or agency proposal to record your assessment.'))
}
function download(name,record){
 const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(record,null,2)],{type:'application/json'}));a.download=name+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000)
}
function exportBtn(){return briefBtn()+btn('Export JSON','exportCase()','','download')}
function exportCase(){
 let [key]=current(),r=fromID(focusId);
 download('SETU-'+page+'-'+focusId,{synthetic:true,notice:'Human review required. No findings of guilt.',engines:['Evidence V1.0','Matching V0.2','Graph V0.2'],savedReview:log[key]||null,...(page==='network'?{proposal:links[+focusId],sample:links[+focusId].support.map(fromID)}:{report:r,evidence:data.scores[r.statement],screen:data.screen[r.id],matches:Object.fromEntries(Object.entries(data.matches).map(([k,a])=>[k,a.filter(p=>p.slice(0,2).includes(r.id))])),agencyProposals:related(r).filter(v=>v.review)})})
}
let prefill='',replayChoice=false; function chooseSample(second){if(busy)return;releaseVoice();clearDraft();$('ocrVerify')?.remove();$('fiction').checked=false;replayChoice=second;populate(second?sample.second:proposal)}
function intake(){
 const input=(k,l,type='text',attrs='')=>'<label>'+l+'<input type="'+type+'" name="'+k+'" maxlength="75" '+attrs+'></label>',dist=(k,l)=>'<label>'+l+'<select name="'+k+'" '+(k==='district'?'required':'')+'><option value="">Unknown</option>'+options([...data.districts].sort())+'</select></label>';
 return head('New complaint','Import a fictional FIR or enter the case details manually.',btn('Load Pune example','chooseSample(false)','','files')+btn('Load Nanded example','chooseSample(true)','','network'))+
 '<div class="notice note">'+(live?'Local prototype for fictional adults only. Do not enter genuine names, contact information or police records. Submitted demos are saved on this computer.':'Offline replay · Each example replays separately from the original register. Run Start SETU.cmd to analyse new text.')+'</div>'+voicePanel()+uploadPanel()+'<form id="complaint"><fieldset id="fields" style="border:0;padding:0;margin:0"><section>'+bar('01 · Report')+'<div class="pad formgrid">'+dist('district','Reporting district *')+'<label>Statement language<select name="language"><option value="en">English</option><option value="mr">Marathi</option><option value="hi">Hindi</option></select></label>'+input('date','Journey date','date')+'<label class="full">Statement *<textarea name="statement" rows="4" required maxlength="1200" placeholder="Enter the fictional statement in the selected language."></textarea></label></div></section>'+
 '<section class="stack">'+bar('02 · Person details')+'<div class="pad formgrid">'+input('given','Given name')+input('surname','Surname')+input('age','Age','number','min="18" max="100"')+input('relative','Relative')+dist('home','Home district')+input('mark','Distinguishing mark')+input('contact','Household token')+'</div></section><section class="stack">'+bar('03 · Journey and recruitment')+'<div class="pad formgrid">'+dist('origin','Origin')+dist('destination','Destination')+dist('recruitment','Recruitment district (if stated)')+'<label>Recruitment source note<input name="recruitmentNote" maxlength="240" placeholder="Where was the offer made?"></label>'+['agency','sector','vehicle','recruiter','pickup','worksite'].map(k=>input(k,title(k)+' token','text','list="'+k+'-list"')+'<datalist id="'+k+'-list">'+options([...new Set(rows.map(r=>r.incident[k]).filter(Boolean))].sort())+'</datalist>').join('')+'</div><div class="pad muted">Use existing simulation tokens for shared resources. Leave unknown fields blank. The system does not infer these fields reliably from text.</div></section></fieldset><section class="stack pad"><label class="tick"><input type="checkbox" required id="fiction"> I confirm this is a fictional demonstration.</label><div class="row stack"><button id="submit" class="primary">Analyse complaint</button><span id="progress" role="status"></span></div></section></form>'
}
function populate(values){
 if($('complaint').elements.recruitment){$('complaint').elements.recruitment.value='';$('complaint').elements.recruitmentNote.value=''}
 const form=$('complaint');for(const [key,v] of Object.entries(values))if(form.elements.namedItem(key))form.elements.namedItem(key).value=v??'';
}
function formInit(){initUpload();initVoice();
 if(!live){chooseSample(false);$('fields').disabled=true}
 else if(prefill){const r=fromID(prefill);populate({...r.person,...r.incident,language:r.language,statement:r.statement,district:''})}
 prefill='';status();
 $('complaint').onsubmit=async e=>{
 e.preventDefault();if(busy)return;
 if(e.target.dataset.pending){$('progress').textContent='File not applied. Extract and apply it, or choose Use manual form to keep the current entries.';return}
 const body={...Object.fromEntries(new FormData(e.target)),synthetic:true};
 busy=true;status();$('fields').disabled=true;$('progress').textContent='Scoring evidence, comparing reports and rebuilding network links…';
 try{
 let fresh=replayChoice?sample.follow:sample.replay;
 if(live){const res=await fetch('/api/analyse',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});fresh=await res.json();if(!res.ok)throw Error(fresh.error||'Check the SETU terminal.')}
 const old=(live?data:sample.seed).links.filter(v=>v.review).map(v=>v.a+'|'+v.b);
 update(fresh);busy=false;const r=rows.at(-1);
 const added=related(r).filter(v=>v.review&&!old.includes(v.a+'|'+v.b)).length;
 notification=(live?'Live analysis complete. ':'Recorded example replayed. ')+added+(added===1?' new agency proposal':' new agency proposals')+' involving this agency. No automatic merge or enforcement action.';
 openVoiceSource(r);go('case',r.id);notification=''
 }catch(err){busy=false;$('fields').disabled=!live;$('progress').textContent=err.message;status()}
 }
}
function guide(){return head('Challenge walkthrough','A reproducible path through the synthetic workspace.',makeNew())+'<section class="pad"><article><h2>01 · Start with the Pune follow-up</h2><p>Choose New complaint and Load Pune example. In live mode you can instead upload FIR-samples/en.pdf, extract details, check the source lines and apply the draft. Confirm fictional data and analyse. The follow-up intentionally uses a person and journey already recorded in Satara. The seeded replay produces one person suggestion and two journey suggestions. Repeated submissions can change these counts.</p><h2>02 · Inspect the statement</h2><p>Read the statement and compare the high-recall and balanced modes. Check denial and uncertainty before treating any flag as supporting evidence. The scores are uncalibrated signals.</p><h2>03 · Verify the cross-district suggestions</h2><p>Open an identity match and compare the individual fields. Save your review, then open a journey match. Different people can travel together. A repeated report may describe the same source.</p><h2>04 · Trace the agency link</h2><p>Use Agency context to inspect the two agencies and the shared recruiter, worksite or transport. Review the dated supporting statements. A proposed link can predate this complaint. A community or shared resource alone never establishes wrongdoing.</p><h2>05 · Try the Nanded example</h2><p>Load the Nanded example in New complaint. This Marathi statement describes a separate journey. On the original register one held link enters secondary review. Open its evidence trail and check why one side still needs corroboration. Offline examples start independently.</p><h2>06. Check an alternative</h2><p>In live mode, try a new complaint with a voluntary work statement and no known agency. Review individual evidence even when no network link appears. Inspect Held back in Network explorer to see why some agency connections did not qualify.</p><h2>07. Explore the map</h2><p>Choose Investigation map, then Recruitment and Pune. Select Agency evidence to inspect corroboration. Use Map evidence to see only the linked reports. Reset map clears the scope. The eight example location notes are fictional additions. Transport arrows show reported endpoints only.</p><h2>Scope and limits</h2><p>This workspace starts from 481 reports in simulated dataset 37. It is disconnected from official systems. V1.0 scores a single passage. Names and journey details are entered separately. V0.2 compares only reports filed in different districts. The graph requires recurring evidence and discounts duplicates. Primary review requires at least two estimated sources per side. Other qualifying links enter secondary review. Reviewer notes are browser-local and do not train the models.</p><p>Choose Investigation PDF on a case, match, agency review or selected map group. Review notes are opt-in. Use Download PDF in live mode or Print / Save as PDF offline.</p></article></section>'}
async function boot(){
 status();draw();
 if(!live)return;
 try{const response=await fetch('/api/state');update(await response.json());if(page==='home'||page==='atlas')draw()}catch{liveState='failed';status();return}
 async function check(){try{liveState=(await (await fetch('/api/status')).json()).status}catch{liveState='failed'}status();if(liveState==='warming')setTimeout(check,2000)}
 check()
}
boot();
