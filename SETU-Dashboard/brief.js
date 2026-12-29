let briefRequest=null,briefReview=null,priorTitle='';
function briefBtn(){return btn('Investigation PDF','openBrief()','primary','files')}
function openBrief(){
 let ids=[],key='',caption='';
 if(page==='atlas'){
   const g=mapGroups.find(g=>g.key===geoState.key)||mapGroups[0];
   if(!g)return toast('Select a map group with reports.');
   ids=[...new Set(g.items.flatMap(v=>v.reports.map(r=>r.id)))];
   caption=layers[geoState.layer]+' · '+g.name+(geoState.month?' · '+geoState.month:'')+(geoState.filter?' · '+geoState.filter:'');key=g.key;
 }else{
   [key]=current();
   if(page==='network')ids=links[+focusId].support.slice();
   else ids=page==='case'?[focusId]:focusId.split('|').slice(1);
 }
 priorTitle=document.title;
 const saved=page==='atlas'?null:log[key];
 briefReview=saved?{decision:saved.decision,time:saved.time,notes:saved.notes}:null;
 briefRequest={kind:page,key,ids,caption,stamp:new Date().toISOString(),review:null};
 try{renderBrief(briefRequest)}catch(e){closeBrief();toast(e.message)}
}
function closeBrief(){$('briefLayer')?.remove();document.body.classList.remove('brPrinting');document.title=priorTitle}
function chooseNotes(enabled){briefRequest.review=enabled?briefReview:null;renderBrief(briefRequest)}
async function saveBrief(){
 const b=$('brSave'),msg=$('brMsg'),req=briefRequest;
 b.disabled=true;msg.textContent='Creating local PDF…';
 try{
   const res=await fetch('/api/report',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(req)});
   if(!res.ok)throw Error((await res.json()).error||'Use Print / Save as PDF.');
   const a=document.createElement('a');a.href=URL.createObjectURL(await res.blob());a.download=briefName(req)+'.pdf';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000);msg.textContent='PDF ready';
 }catch(e){msg.textContent=e.message+' Try Print / Save as PDF.'}finally{b.disabled=false}
}
function briefName(q){return 'SETU-'+q.kind+'-'+q.key.replace(/[^a-zA-Z0-9-]/g,'-').slice(0,52)+'-'+q.stamp.slice(0,10)}
function briefMap(src){
 const m=sample.geo,names=[...new Set(src.flatMap(r=>[r.district,xyz(r).origin,xyz(r).destination,hiring(r)?.place]).filter(n=>m[n]))];
 const paths=Object.entries(m).map(([n,g])=>'<path d="'+g[2]+'" stroke="white" stroke-width="2" fill-rule="evenodd" fill="'+(names.includes(n)?'#9fd9ce':'#d4e1e7')+'"/>').join('');
 let journeys=new Set(),arcs='';
 for(const r of src){
   const {origin:a,destination:b}=xyz(r);if(!m[a]||!m[b]||a===b||journeys.has(a+b))continue;
   journeys.add(a+b);
   const [x,y]=m[a],[u,v]=m[b],angle=Math.atan2(v-y,u-x)*180/Math.PI;
   arcs+='<path d="M'+x+' '+y+' L'+u+' '+v+'" stroke="#c85b20" stroke-width="5" fill="none"/><path d="M-8 -9 L10 0 L-8 9Z" fill="#a34010" transform="translate('+((x+u)/2)+' '+((y+v)/2)+') rotate('+angle+')"/>';
 }
 const dots=names.map((n,i)=>'<g transform="translate('+m[n][0]+' '+m[n][1]+')"><circle r="18" stroke="white" stroke-width="3" fill="#0b5463"/><text y="7" font-size="20" font-weight="700" text-anchor="middle" fill="white">'+(i+1)+'</text></g>').join('');
 return '<div class="brMap"><svg viewBox="10 5 800 640">'+paths+arcs+dots+'</svg><div><b>Maharashtra</b><div class="brSub">District reference points</div><div style="columns:'+(names.length>8?2:1)+';font-size:12px">'+names.map((n,i)=>'<div style="break-inside:avoid"><b>'+(i+1)+'</b> &nbsp;'+esc(n)+'</div>').join('')+'</div><div class="brSub">'+journeys.size+' distinct inter-district routes. Arrows join reported endpoints. Roads, stops and live positions are unknown.</div></div></div>'
}
function renderBrief(q){
 const {ids,kind,key,review}=q,src=ids.map(fromID),isNet=kind==='network',isPair=kind==='pair';
 const target=isNet?links.find(v=>v.a+'|'+v.b===key):null;
 if(src.some(r=>!r)||isNet&&!target||!src.length&&!isNet)throw Error('Selection unavailable. Reload the dashboard.');
 const date=new Date(q.stamp).toISOString().slice(0,16).replace('T',' ')+' UTC';
 const label=({case:'Case review',network:'Agency link review',pair:'Match review',atlas:'District review'})[kind];
 const subtitle=isNet?target.a+' ↔ '+target.b:kind==='atlas'?q.caption:ids.join(' ↔ ');
 const scope=new Set(ids),matches=[];
 for(const k of ['person','incident'])for(const p of data.matches[k])if(p.slice(0,2).some(id=>scope.has(id)))matches.push({k,p,focus:isPair&&[k,p[0],p[1]].join('|')===key});
 matches.sort((a,b)=>Number(b.focus)-Number(a.focus)||b.p[2]-a.p[2]);
 const proposals=isNet?[target]:links.filter(v=>v.review&&src.some(r=>[v.a,v.b].includes(xyz(r).agency))).sort((a,b)=>Number(b.support.some(id=>scope.has(id)))-Number(a.support.some(id=>scope.has(id)))||b.score-a.score);
 const support=proposals.filter(v=>v.review&&v.support.some(id=>scope.has(id)));
 const screened=src.filter(r=>data.screen[r.id]==='strong'),caution=src.filter(r=>data.screen[r.id]==='check wording'||data.scores[r.statement].assertion!=='AFFIRMED');
 const missing=src.filter(r=>!xyz(r).origin||!xyz(r).destination);
 const unique=arr=>[...new Set(arr)];
 const texts=unique(src.flatMap(r=>data.scores[r.statement].high_recall.review));
 const sub=v=>'<div class="brSub">'+v+'</div>',card=v=>'<div class="brCard">'+v+'</div>',warn=v=>'<div class="brWarn">'+v+'</div>';
 const heading=(n,t)=>'<div class="overB">'+n+'</div><div class="brH">'+t+'</div>';
 const row=(l,r)=>'<div class="brRow"><b>'+l+'</b><span class="brTag">'+r+'</span></div>';
 const num=v=>Number(v).toFixed(3),join=a=>a.map(esc).join(' · ')||'None';
 $('briefLayer')?.remove();document.body.classList.add('brPrinting');document.title=briefName(q);
 const layer=document.createElement('div');layer.id='briefLayer';document.body.appendChild(layer);
 layer.innerHTML='<div id="briefTools">'+btn('Close','closeBrief()')+(briefReview?'<label><input type="checkbox" '+(review?'checked':'')+' onchange="chooseNotes(this.checked)"> Include saved review</label>':'')+'<span id="brMsg"></span>'+btn('Print / Save as PDF','window.print()')+(live?'<button id="brSave" class="primary" onclick="saveBrief()">Download PDF</button>':'')+'</div>';
 let body,pages=[];
 function sheet(){
   const node=document.createElement('div');node.className='sheet';
   node.innerHTML='<div class="sheetHead"><b>SETU</b><span>MAHARASHTRA &nbsp; / &nbsp; INVESTIGATION DESK</span><span>FICTIONAL DATA &nbsp; • &nbsp; REVIEW ONLY</span></div><div class="sheetBody"></div><div class="sheetEnd"><span>'+esc(label)+' &nbsp; / &nbsp; '+esc(ids[0]||target?.a||'')+'</span><span>'+esc(date)+'</span><b></b></div>';
   layer.appendChild(node);pages.push(node);body=node.querySelector('.sheetBody')
 }
 function add(html,continuation=''){
   let item=document.createElement('div');item.innerHTML=html;body.appendChild(item);
   if(body.scrollHeight>body.clientHeight+1){
      item.remove();sheet();if(continuation)add(heading('Continued',continuation));body.appendChild(item);
      if(body.scrollHeight>body.clientHeight+1)throw Error('This selection exceeds an A4 page. Try a shorter excerpt.')
   }
 }
 function section(n,t,blocks){
   if(n.startsWith('02')||n.startsWith('05')&&src.length||n.startsWith('03')&&matches.length>2||n.startsWith('04')&&proposals.length)sheet();
   add(heading(n,t)+blocks[0]);for(const x of blocks.slice(1))add(x,t)
 }
 sheet();
 add('<div class="heroB"><b>'+label+' &nbsp; / &nbsp; Decision support</b><strong>Investigation report</strong>'+esc(subtitle)+'</div>');
 add('<div class="brGrid">'+[[src.length,'Source reports'],[matches.length,'Candidate pairs'],[support.length,'Supported proposals']].map(([n,l])=>'<div><b>'+n+'</b>'+l+'</div>').join('')+'</div>');
 add(heading('01 · Assessment','What needs checking')+
 (isNet?'The selected agency pair is in <b>'+esc(title(target.queue))+'</b> status. '+esc(target.reason)+'. '+(target.support.length?'The source records below are the graph’s selected evidence trail.':'No qualifying evidence trail is available. The lack of corroboration does not resolve the underlying reports.'):
 isPair?'The two selected reports were flagged for a possible '+(key.startsWith('person')?'identity':'shared journey')+' match. Confirm their relationship independently before combining any records.':
 'The selection covers '+unique(src.map(r=>r.district)).length+' filing district(s). Match suggestions below include other reports linked directly to this selection.')+
 '<p>'+'Strong indicator screen met by '+screened.length+' of '+src.length+(src.length===1?' report.':' reports.')+' Wording checks needed for '+caution.length+'. Incomplete routes in '+missing.length+(missing.length===1?' report.':' reports.')+'</p>'+
 warn('This fictional exercise records leads for human review. Scores do not establish identity, exploitation or responsibility. No enforcement action is authorised.'));
 if(review)add(card(row('Saved review',esc(review.decision))+sub(esc(review.time))+'<div>'+esc(review.notes||'No note entered.')+'</div>'),'Saved review');
 else add(sub('Reviewer notes omitted. Only an explicitly selected saved review is included.'));
 const tasks=[];
 if(caution.length)tasks.push(['Check wording first','Read the full context of '+join(caution.slice(0,3).map(r=>r.id))+' for denial, reported speech or uncertainty. Exclude rejected claims from corroboration.']);
 if(matches.some(m=>m.k==='person'))tasks.push(['Resolve identity independently','Compare names in the original script, age, relative, home and marks. Shared names and household tokens can describe different people.']);
 if(matches.some(m=>m.k==='incident')||src.length)tasks.push(['Reconstruct the timeline','Separate filing district from journey endpoints. '+(missing.length?'Confirm missing endpoints with the reporting source. ':'')+'Check dates and vehicle references against independent records. A shared ride can be legitimate.']);
 if(proposals.length)tasks.push(['Test the agency explanation','Verify recruiter and worksite identifiers against their source documents. Check for shared contractors and duplicated reports before treating accounts as independent.']);
 if(texts.length)tasks.push(['Clarify reported conditions','Review the original language and seek independent clarification of '+esc(texts.slice(0,3).map(title).join(', ').toLowerCase())+'. Distinguish voluntary work from coercion.']);
 tasks.push(['Record the decision','Document contradictions, missing evidence and the reviewer’s rationale. Keep unresolved suggestions separate.']);
 add(heading('Verification plan','Recommended checks')+tasks.map(([h,d],i)=>'<div class="brLine"><span>0'+(i+1)+'</span><div><b>'+h+'</b><br>'+d+'</div></div>').join(''),'Verification plan');
 const records=src.map(r=>{
    const ev=data.scores[r.statement],inc=xyz(r),keys=unique([...ev.high_recall.review,...ev.balanced.review]);
    const alerts=keys.map(l=>'<div><b>'+esc(title(l))+'</b> · '+(ev.high_recall.review.includes(l)?num(ev.high_recall.scores[l]):'below')+' / '+(ev.balanced.review.includes(l)?num(ev.balanced.scores[l]):'below')+'</div>').join('');
    return card(row(esc(r.id)+' · '+esc(r.district),esc(title(ev.assertion))+' / '+esc(title(data.screen[r.id])))+
      sub(esc(nameOf(r))+' · Age '+esc(r.person.age??'unknown')+' · '+esc(inc.agency||'Agency unknown')+' · '+esc(r.language.toUpperCase()))+
      (r.voice?'<p>Reviewed voice statement · SETU Voice '+({v6:'V0.6 Hybrid',v5:'V0.5 Hybrid',hybrid:'V0.4 Hybrid',indic:'V0.3 IndicConformer',plain:'V0.2 Medium plain',v2:'V0.2 Medium',small2:'V0.2 Small'}[r.voiceEngine]||'V0.1 Small')+' · Audio not retained</p>':'')+'<div class="brQuote" lang="'+esc(r.language)+'">'+esc(r.statement)+'</div>'+
      (caution.includes(r)?warn('Wording check required. Do not treat a model flag as an affirmed claim.'):'')+
      (alerts?'<div class="brFields">'+alerts+'</div>':sub('No indicator crossed either threshold. This cannot rule out exploitation.')))
 });
 section('02 · Source statements','Exploitation indicators',[sub('Each line shows high-recall / balanced scores that met their respective cutoffs of 0.1491 and 0.2276. The assertion and graph screen are separate checks. Scores are uncalibrated.')+(records.shift()||warn('No supporting statement was selected by the graph. Check the source files independently.')),...records]);
 const pairCards=matches.slice(0,12).map(({k,p,focus})=>{
    const [a,b]=p.slice(0,2).map(fromID),fields=Object.keys(a[k]),same=[],diff=[],absent=[];
    for(const f of fields){const u=a[k][f],v=b[k][f];if(u==null||v==null||u===''||v==='')absent.push(title(f));else if(u===v)same.push(title(f));else diff.push(title(f))}
    const cut=data.thresholds[k];
    return card(row((focus?'Selected · ':'')+(k==='person'?'Person':'Journey')+' · '+esc(title(p[3])),num(p[2])+' score')+
    '<b>'+esc(a.id)+' ↔ '+esc(b.id)+'</b>'+sub(esc(a.district)+' / '+esc(b.district)+' · Main cutoff '+num(cut.priority??cut.standard)+' · Secondary '+num(cut.sensitive))+
    '<div>Same &nbsp; '+join(same)+'</div><div>Different &nbsp; '+join(diff)+'</div>'+sub('Missing on either side · '+join(absent))+
    (focus||matches.length===1?'<div class="brFields">'+fields.filter(f=>a[k][f]!=null||b[k][f]!=null).map(f=>'<div><b>'+esc(title(f))+'</b><br>'+esc(a[k][f]??'Unknown')+' / '+esc(b[k][f]??'Unknown')+'</div>').join('')+'</div>'+sub('Values follow the report ID order above.'):''))
 });
 section('03 · Cross-district review','Matched cases',[sub('Showing '+pairCards.length+' of '+matches.length+' direct suggestions, selected pair first, then highest scores. Field comparisons are literal. The models also use similarity, timing and other context. A journey match can involve different people.')+(pairCards.shift()||card('No matching pair met a review cutoff for this selection.')),...pairCards]);
 const agencyCards=proposals.slice(0,6).map((v,i)=>{
    const used=v.support.filter(id=>scope.has(id));
    return card(row(esc(v.a)+' ↔ '+esc(v.b),esc(title(v.queue))+' · '+num(v.score))+
     sub(esc(v.reason))+(used.length?'<b>Selected support</b> · '+join(used):warn(v.review?'Agency context only. The selected reports are outside this proposal’s evidence trail.':'Held back. Shared resources alone do not support a network conclusion.'))+
     (i===0&&v.tokens.length<=6?graphView(v):'')+
     '<div class="brFields"><div>Resources · '+num(v.resource)+'</div><div>Evidence · '+num(v.evidence)+'</div><div>Route and timing · '+num(v.context)+'</div><div>Estimated sources · '+v.source_counts.join(' / ')+'</div></div>'+
     sub('Full trail · '+join(v.support))+
     '<div>'+v.tokens.slice(0,8).map(([k,id,n,w])=>esc(title(k))+' · '+esc(id)+' · '+n+' agencies · weight '+num(w)).join('<br>')+'</div>'+(v.tokens.length>8?sub('First eight shared tokens shown.'):''))
 });
 section('04 · Graph review','Network connections',[sub('Showing '+agencyCards.length+' of '+proposals.length+' relevant links. Review weight combines shared resources, evidence and context. Frequent resources are discounted. Recurrence and independent sources also affect review eligibility.')+(agencyCards.shift()||card('No proposed agency link concerns the selected reports. This does not establish safety or rule out exploitation.')),...agencyCards]);
 const places=src.map(r=>{
   const h=hiring(r),inc=xyz(r);
   return card(row(esc(r.id)+' · Filed in '+esc(r.district),esc(when(inc.date)))+
    '<b>'+esc(inc.origin||'Unknown')+' → '+esc(inc.destination||'Unknown')+'</b> · '+esc(inc.vehicle||'Vehicle unknown')+
    (h?sub((h.example?'Added fictional map note':'Recruitment source')+' · '+esc(h.place)+' · '+esc(h.note)):sub('Recruitment district unknown.')))
 });
 section('05 · Location evidence','Reported geography',[(src.length?briefMap(src):card('No source locations available.'))+sub('Illustrative boundaries adapted from Guneet Narula, Indian District Boundaries (MIT) · DataMeet contributors. Recruitment notes do not influence matching.'),...places,
 card('<b>Scope and reproducibility</b>'+sub('SETU · Evidence V1.0 · Person and incident matching V0.2 · Knowledge graph V0.2. This snapshot uses '+rows.length+' synthetic reports. Retain the source IDs to check the register. Counts can include repeated reports. No official police data is connected.'))]);
 pages.forEach((p,i)=>p.querySelector('.sheetEnd b').textContent=(i+1)+' / '+pages.length);
 $('brMsg').textContent=pages.length+' pages · A4';
 layer.scrollTop=0;
}
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&$('briefLayer'))closeBrief()})
