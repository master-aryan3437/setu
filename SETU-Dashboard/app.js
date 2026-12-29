'use strict';
const $=k=>document.getElementById(k),live=location.protocol==='http:',sample=JSON.parse($('sample').textContent),proposal=sample.example;
let data=sample.seed,rows,byId,links,liveState=live?'warming':'offline',page='home',focusId='',offset=0,term='',district='',filter='',qtype='person',level='review',agencyTerm='',netQueue='primary',highlight=0,notification='',busy=false;
const paths={home:'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',files:'M3 6h7l2 2h9v12H3zM3 6V4h6l2 2',user:'M8 7a4 4 0 1 0 8 0a4 4 0 1 0-8 0M4 21v-2a6 6 0 0 1 6-6h4a6 6 0 0 1 6 6v2',trip:'M3 5h12a3.5 3.5 0 1 1 0 7H9a3.5 3.5 0 1 0 0 7h12M18 16l3 3-3 3',network:'M5 5l14 3-8 12zM2 5a3 3 0 1 0 6 0a3 3 0 1 0-6 0M16 8a3 3 0 1 0 6 0a3 3 0 1 0-6 0M8 20a3 3 0 1 0 6 0a3 3 0 1 0-6 0',check:'M5 4h14v17H5zM9 4V2h6v2M8 12l3 3 5-6',plus:'M12 5v14M5 12h14',search:'M3 10a7 7 0 1 0 14 0a7 7 0 1 0-14 0M15 15l6 6',arrow:'M9 5l7 7-7 7',info:'M2 12a10 10 0 1 0 20 0a10 10 0 1 0-20 0M12 11v6M12 7v.5',download:'M12 3v12M7 10l5 5 5-5M4 16v5h16v-5',pin:'M4 10a8 8 0 1 1 16 0q0 5-8 12Q4 15 4 10M9 10a3 3 0 1 0 6 0a3 3 0 1 0-6 0'};
const ico=k=>'<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true"><path d="'+paths[k]+'"/></svg>';
const esc=x=>String(x??'—').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;').replaceAll("'",'&#39;'),title=x=>x.toLowerCase().replaceAll('_',' ').replace(/^./,v=>v.toUpperCase()),chip=(s,c='')=>'<span class="chip '+c+'">'+esc(s)+'</span>',btn=(s,action,c='',icon='')=>'<button type="button" class="'+c+'" onclick="'+action+'">'+(icon?ico(icon):'')+s+'</button>',link=(s,fn)=>btn(s,fn,'link'),empty=s=>'<div class="empty">'+s+'</div>',field=(a,b)=>'<div class="line"><span class="muted">'+esc(a)+'</span><b class="wrap">'+esc(b)+'</b></div>',box=(ic,c='')=>'<span class="box '+c+'">'+ico(ic)+'</span>';
function update(s){data=s;rows=s.rows;byId=new Map(rows.map(r=>[r.id,r]));links=s.links}
update(data);
const options=(a,k='')=>a.map(v=>'<option '+(v===k?'selected':'')+'>'+esc(v)+'</option>').join(''),nameOf=r=>[r.person.given,r.person.surname].filter(Boolean).join(' ')||'Name unknown',short=s=>s?'…'+s.slice(-5):'—',fromID=id=>byId.get(id),flags=r=>data.scores[r.statement].high_recall.review,xyz=r=>r.incident,caseGo=id=>"go('case','"+id+"')",netGo=v=>"go('network','"+links.indexOf(v)+"')",clink=r=>link(esc(nameOf(r)),caseGo(r.id)),when=d=>d?new Date(d+'T12:00:00').toLocaleDateString('en-GB',{day:'numeric',month:'short',year:'numeric'}):'Unknown date';
const panels=[['home','Overview','home'],['register','Case register','files'],['matches','Match review','user'],['networks','Network explorer','network'],['atlas','Investigation map','pin'],['reviews','Review log','check']];
const navBtn=([id,t,icon])=>btn(t,"go('"+id+"')",page===id||(id==='networks'&&page==='network')||(id==='register'&&page==='case')||(id==='matches'&&page==='pair')?'active':'',icon);
const makeNew=()=>btn('New complaint',"go('intake')",'primary','plus');
function head(t,p,act=''){return '<div class="heading"><div><h1>'+t+'</h1><p>'+p+'</p></div><div class="actions">'+act+'</div></div>'}
function bar(t,act=''){return '<div class="bar"><h2>'+t+'</h2>'+act+'</div>'}
function toast(t){$('toast').hidden=false;$('toast').textContent=t;clearTimeout(toast.timer);toast.timer=setTimeout(()=>$('toast').hidden=true,4800)}
let log={};try{log=JSON.parse(localStorage.getItem('setu.demo.review.v1')||'{}')}catch{}
function go(p,id=''){
 if(busy)return toast('Analysis is still running.');
 if(caseRecording&&(p!=='case'||id!==caseRecording.id)){URL.revokeObjectURL(caseRecording.url);caseRecording=null}
 if(p!==page)offset=0;
 if(p==='register'&&page!=='register'){term='';district='';filter=''}
 if(p==='networks'&&page!=='networks'){agencyTerm='';netQueue='primary'}
 page=p;focusId=id;$('side').classList.remove('open');draw();window.scrollTo(0,0)
}
function draw(){
 $('nav').innerHTML='<div class="eyebrow">Workspace</div>'+panels.map(navBtn).join('')+'<div style="height:18px"></div><div class="eyebrow">Intake</div>'+navBtn(['intake','New complaint','plus']);
 $('help').innerHTML=navBtn(['guide','Demo guide','info']);
 $('app').innerHTML=({atlas,home,register,matches,networks,case:dossier,pair,network,guide,intake,reviews})[page]();
 if(page==='intake')formInit();
}
function status(){
 $('status').textContent=({ready:'Live · local',warming:'Loading engines',failed:'Engines unavailable',offline:'Offline replay'})[liveState];
 $('status').className=liveState==='ready'?'ready':'';
 if($('submit')){$('submit').disabled=busy||(live&&liveState!=='ready');$('submit').textContent=busy?'Analysing…':!live?'Run sample replay':liveState==='ready'?'Analyse complaint':liveState==='failed'?'Engine unavailable':'Loading engines…'}
}
$('glass').innerHTML=ico('search');$('find').onsubmit=e=>{e.preventDefault();if(busy)return;go('register');term=$('search').value.trim();district=filter='';offset=0;draw();$('search').value=''};
function tiles(){
 const a=[['files','Reports',rows.length,'register','blue'],['user','Person suggestions',data.matches.person.filter(p=>p[3]==='review').length,'person',''],['trip','Journey suggestions',data.matches.incident.filter(p=>p[3]==='review').length,'incident','purple'],['network','Primary links',links.filter(q=>q.queue==='primary').length,'networks','orange']];
 return '<div class="tiles">'+a.map(([ic,t,n,p,c])=>btn(box(ic,c)+'<div><small>'+t+'</small><b>'+n+'</b></div>',p==='person'||p==='incident'?"qtype='"+p+"';level='review';go('matches')":"go('"+p+"')",'tile')).join('')+'</div>'
}
function graphView(v){
 const ids=[v.a,v.b],ts=v.tokens, height=340,y=height/2;
 let s='<div class="node"><svg viewBox="0 0 620 340" role="img" aria-label="Agency and shared resource diagram">';
 const txt=(x,y,a,size=13,fill='#26485b',weight=600)=>'<text x="'+x+'" y="'+y+'" font-size="'+size+'" font-weight="'+weight+'" text-anchor="middle" fill="'+fill+'">'+esc(a)+'</text>';
 const icon=(k,x,yy)=>'<g transform="translate('+(x-11)+' '+(yy-11)+') scale(.92)" fill="none" stroke="white" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="'+paths[k]+'"/></g>';
 const style={recruiter:['#3772c1','user'],worksite:['#b27a25','files'],pickup:['#7459b9','pin'],vehicle:['#7459b9','trip']};
 ts.forEach(([k,id,n,w],j)=>{
 const yy=43+(j+.5)*(254/ts.length),x=310,co=style[k][0];
 for(const xx of [112,508])s+='<path d="M'+xx+' 170 C'+(xx<310?212:408)+' 170 '+(xx<310?185:435)+' '+yy+' 310 '+yy+'" stroke="'+co+'" stroke-width="'+(1+w*1.55)+'" fill="none" opacity=".55" '+(n>5?'stroke-dasharray="5 4"':'')+'/>';
 s+='<g><title>'+esc(id)+' · '+n+' agencies</title><rect x="231" y="'+(yy-22)+'" width="158" height="44" rx="11" fill="white" stroke="#c8d8e2"/><circle cx="255" cy="'+yy+'" r="16" fill="'+co+'"/>'+icon(style[k][1],255,yy)+txt(327,yy-2,title(k),13)+txt(327,yy+13,short(id)+' · '+n+' agencies',10,'#6c8195',500)+'</g>'
 });
 ids.forEach((id,j)=>{const x=j?508:112;s+='<g><circle cx="'+x+'" cy="170" r="41" fill="#d3eeea"/><circle cx="'+x+'" cy="170" r="32" fill="#10796f"/>'+icon('network',x,170)+txt(x,231,'Agency '+short(id),14)+txt(x,248,v.source_counts[j]+' supporting sources',11,'#587588',500)+'</g>'});
 return s+'</svg></div><div class="legend"><span><i class="dot"></i>Agency</span><span><i class="dot" style="background:#3772c1"></i>Recruiter</span><span><i class="dot" style="background:#7459b9"></i>Transport</span><span><i class="dot" style="background:#b27a25"></i>Worksite</span></div>'
}
function graphBox(v){return '<section class="graphcard">'+bar('Network preview',link('Inspect link →',netGo(v)))+graphView(v)+'</section>'}
function home(){
 const list=links.filter(v=>v.review).slice(0,4);
 return head('Investigation overview',data.districts.length+' districts · Maharashtra · Synthetic case register',btn('Map',"go('atlas')",'','pin')+btn('Demo guide',"go('guide')",'','info')+makeNew())+tiles()+'<div class="grid">'+graphBox(list[highlight]||list[0])+'<section class="queue">'+bar('Primary review',link('View all →',"go('networks')"))+list.map((v,i)=>'<button class="item" onclick="'+netGo(v)+'">'+box('network',i%2?'blue':'')+'<div><strong>'+short(v.a)+' ↔ '+short(v.b)+'</strong><small>'+v.tokens.length+' shared resources · '+v.source_counts.reduce((a,b)=>a+b,0)+' sources</small></div><span class="spacer">'+chip(v.score.toFixed(2),'grey')+'</span>'+ico('arrow')+'</button>').join('')+'</section></div><section>'+bar('Latest reports',link('Case register →',"go('register')"))+reportTable([...rows].reverse().slice(0,6))+'</section>'
}
function table(headers,body){return '<div class="scroll"><table><thead><tr>'+headers.map(t=>'<th>'+t+'</th>').join('')+'</tr></thead><tbody>'+body+'</tbody></table></div>'}
const tr=(fn,cols)=>'<tr tabindex="0" onclick="'+fn+'" onkeydown="if(event.key===\'Enter\'){'+fn+'}">'+cols.map(c=>'<td>'+c+'</td>').join('')+'</tr>';
function reportTable(rs){return rs.length?table(['Report','Person','Reporting district','Journey date','Evidence indicators',''],rs.map(r=>tr(caseGo(r.id),['<span class="mono">'+esc(r.id)+'</span>',esc(nameOf(r)),esc(r.district),when(xyz(r).date),flags(r).length?chip(title(flags(r)[0]),'orange')+(flags(r).length>1?' +'+(flags(r).length-1):''):chip('None','grey'),ico('arrow')])).join('')):empty('No matching reports. Try another name or district.')}
function paging(a,fn){
 if(offset>=a.length)offset=0;
 return fn(a.slice(offset,offset+15))+'<div class="bar"><small>'+ (a.length?offset+1:0)+'–'+Math.min(offset+15,a.length)+' of '+a.length+'</small><div class="row">'+(offset?btn('Previous','offset-=15;draw();window.scrollTo(0,0)'):'')+(offset+15<a.length?btn('Next','offset+=15;draw();window.scrollTo(0,0)'):'')+'</div></div>'
}
function register(){
 let a=[...rows].reverse().filter(r=>(!district||r.district===district)&&(!term||[r.id,r.district,nameOf(r),r.incident.agency,r.statement].join(' ').toLowerCase().includes(term.toLowerCase()))&&(!filter||filter==='added'&&r.id.startsWith('DEMO')||filter==='flag'&&flags(r).length));
 return head('Case register','Select any report to inspect its evidence, matches and network context.',makeNew())+'<section><div class="bar"><input style="max-width:290px" id="term" value="'+esc(term)+'" placeholder="Search and press Enter" onkeydown="if(event.key===\'Enter\'){term=this.value.trim();offset=0;draw()}"><div class="actions"><select aria-label="District" onchange="district=this.value;offset=0;draw()"><option value="">All districts</option>'+options(data.districts,district)+'</select><select aria-label="Report type" onchange="filter=this.value;offset=0;draw()"><option value="">All reports</option><option value="added" '+(filter==='added'?'selected':'')+'>Added here</option><option value="flag" '+(filter==='flag'?'selected':'')+'>With indicators</option></select>'+link('Clear',"term=district=filter='';draw()")+'</div></div>'+paging(a,reportTable)+'</section>'
}
function pairGo(k,p){return "go('pair','"+k+'|'+p[0]+'|'+p[1]+"')"}
function matchTable(k,items){
 return items.length?table(['First report','Second report','Score','Queue',''],items.map(p=>{const [a,b]=p.slice(0,2).map(fromID);return tr(pairGo(k,p),[a,b].map(r=>esc(nameOf(r))+'<br><small>'+esc(r.district)+'</small>').concat([p[2].toFixed(3),chip(title(p[3]),p[3]==='review'?'':'grey'),ico('arrow')]))}).join('')):empty('No cross-district suggestions at the current thresholds.')
}
function tabs(a,current,variable){return '<div class="tabs">'+a.map(([v,t])=>btn(t,variable+"='"+v+"';offset=0;draw()",v===current?'on':'')).join('')+'</div>'}
function matches(){
 const a=data.matches[qtype].filter(v=>v[3]===level);
 return head('Match review','Compare identity and journey separately. Scores rank leads for human review.')+tabs([['person','Same person'],['incident','Same journey']],qtype,'qtype')+'<section>'+bar(a.length+' candidate pairs',tabs([['review','Review'],['secondary','Secondary']],level,'level'))+paging(a,b=>matchTable(qtype,b))+'</section>'
}
function matchSummary(k,r){
 const list=data.matches[k].filter(p=>p.slice(0,2).includes(r.id));
 return '<section>'+bar((k==='person'?'Person matches':'Journey matches')+' · '+list.length)+ (list.map(p=>{let v=fromID(p[0]===r.id?p[1]:p[0]);return '<button class="item" onclick="'+pairGo(k,p)+'">'+box(k==='person'?'user':'trip','blue')+'<div><strong>'+esc(nameOf(v))+'</strong><small>'+esc(v.district)+' · '+title(p[3])+'</small></div><span class="spacer">'+p[2].toFixed(3)+'</span>'+ico('arrow')+'</button>'}).join('')||empty('No candidate above the secondary cutoff.'))+'</section>'
}
function pair(){
 const [k,x,y]=focusId.split('|'),a=fromID(x),b=fromID(y),p=data.matches[k].find(v=>v[0]===x&&v[1]===y);
 if(!a||!b||!p)return empty('This suggestion is no longer active after a graph rebuild.');
 const fields=Object.keys(a[k]);return head(k==='person'?'Identity comparison':'Journey comparison',esc(a.district)+' ↔ '+esc(b.district)+' · '+title(p[3]),briefBtn()+btn('Match review',"go('matches')"))+'<div class="notice">Score <b>'+p[2].toFixed(3)+'</b> · Main cutoff '+(data.thresholds[k].priority||data.thresholds[k].standard).toFixed(3)+' · Secondary '+data.thresholds[k].sensitive.toFixed(3)+'. Values below show literal differences. Models also use phonetics, timing and context.</div><section>'+table(['Field',clink(a),clink(b),'Observation'],fields.map(t=>{const v=a[k][t],u=b[k][t];return '<tr><td>'+title(t)+'</td><td>'+esc(v)+'</td><td>'+esc(u)+'</td><td>'+(!v||!u?chip('Missing','grey'):v===u?chip('Same'):chip('Different','orange'))+'</td></tr>'}).join(''))+'</section>'+reviewBox()
}
