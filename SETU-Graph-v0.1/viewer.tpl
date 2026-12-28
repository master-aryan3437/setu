<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>SETU · Network review</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f4f6f6;color:#163349;font:15px/1.48 system-ui,sans-serif}header{background:#0c293b;color:white;padding:18px 5%;display:flex;align-items:center;gap:22px;flex-wrap:wrap}header b{font-size:22px;letter-spacing:5px}header small{margin-left:auto;color:#92dad2;letter-spacing:2px}main{max-width:1180px;margin:auto;padding:20px}h1{margin:3px 0 6px;font-size:29px;letter-spacing:-.7px}p{margin:5px 0 14px}nav,.row{display:flex;gap:10px;flex-wrap:wrap;align-items:center}button,select{border:1px solid #c8d5da;color:#163349;background:white;border-radius:7px;padding:10px 14px;font:inherit;cursor:pointer}button:hover,select:hover{background:#dcf5ef}#reveal{margin-left:auto;background:#0c6962;color:white}section,article{background:white;border:1px solid #d9e2e6;border-radius:13px;padding:16px;margin-top:14px}section.dark{background:#102f43;color:white;border:0}#state{font-size:18px;font-weight:650;color:#82e1cb}#info{margin-left:auto;color:#c3dbe6}svg{width:100%;display:block;min-width:740px}svg text{font-family:system-ui;fill:white}#diagram{overflow:auto}#truth{background:#fff0cf;padding:14px;border-radius:8px;margin-top:12px}#traces{display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px}article{border-top:4px solid #1b877e;margin:0}article small{color:#4f6676}article p{font-size:16px;font-weight:550}article div{color:#12635e;font-size:13px;overflow-wrap:anywhere}h2{font-size:19px;margin:16px 0 8px}summary{cursor:pointer;font-weight:650}.tiles{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:18px}.tiles div{border-radius:9px;background:#e0ecee;padding:10px 14px;font-size:13px}.tiles b{display:block;font-size:22px}footer{margin:18px 0;color:#526775;font-size:13px}#cluster{font-size:13px;color:#c3dbe6}#cluster button{font-size:12px;padding:5px 8px;margin:4px}#rest{line-height:2} @media(max-width:760px){#traces{grid-template-columns:1fr}.tiles{grid-template-columns:1fr 1fr}#reveal{margin-left:0}main{padding:12px}header{gap:6px}}
</style>
<header><b>SETU</b> Knowledge Graph V0.1 <small>SYNTHETIC CASE LAB</small></header>
<main><h1>Cross-district network review</h1><p>Explore proposed agency links. Shared transport and workplaces can be routine. No link establishes wrongdoing.</p>
<div class="tiles"><div><b>1,971</b>Fictional benchmark reports</div><div><b>34 / 48</b>Networks partly or fully found</div><div><b>25 / 48</b>Exact agency groups recovered</div><div><b>3 / 173</b>Legitimate agencies flagged</div></div>
<nav><select id="filter" aria-label="Examples"><option value="suggested">All proposed links</option><option value="detected">Correct links</option><option value="legit">Legitimate agency flagged</option><option value="false link">All incorrect links</option><option value="busy">Routine shared infrastructure</option><option value="missed">Missed links</option><option value="original">Original 608 reports · unscored</option></select><button id="prev">←</button><span id="pos"></span><button id="next">→</button><button id="reveal">Show simulation answer</button></nav>
<div id="truth" hidden></div>
<section><details id="overview"><summary>Explore all proposed groups in this dataset</summary><p>Each dot represents an agency. Select a direct link to inspect it. Indirect paths do not establish a relationship.</p><div id="map" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(171px,1fr));gap:8px"></div></details></section>
<section class="dark"><div class="row"><span id="state"></span><span id="info"></span></div><div id="diagram"></div><div id="cluster"></div></section>
<h2 id="title"></h2><div id="traces"></div>
<section><details><summary>Inspect reports and matching suggestions</summary><div id="rest"></div></details></section>
<section><details><summary>How a link qualifies</summary><p>Two agencies must share at least two resource types. The graph discounts each resource used by more than five agencies in the simulation. It then looks for three reports across at least two districts with different estimated identities and affirmed or mixed evidence. Two reports must come from different agencies, have distinct estimated journeys and contain a coercion, restriction, threat or violence indicator, 5–120 days apart. Possible person and journey links discount duplicates. This rule is experimental.</p><p>The original 608 reports lack network labels. Their suggestions are unscored. The other four simulations have hidden memberships for auditing. The graph uses no police records.</p></details></section>
<footer>Evidence Engine V1.0 · Person standard and incident priority V0.2 · Synthetic replay only. A missed flag must never be used to dismiss a request for help.</footer></main>
<script>
const {cases,rows,org,neighbors}=PAYLOAD;
const el=id=>document.getElementById(id), esc=x=>String(x??'—').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;'),leg=k=>['routine','busy','denial'].includes(k);
const modes={suggested:q=>q.world!='original'&&q.support.length,legit:q=>q.outcome=='false link'&&q.types.some(leg),busy:q=>q.outcome=='held back'&&q.types.every(leg)&&q.tokens.length>1,original:q=>q.world=='original'};
let list,i;
function go(v){el('filter').value=v.world=='original'?'original':'suggested';list=cases.filter(modes[el('filter').value]);i=list.indexOf(v);el('overview').open=false;draw()}
function overview(q){
 const edges=cases.filter(v=>v.world==q.world&&v.support.length),groups=[];
 for(const edge of edges){
  const people=new Set([edge.a,edge.b]);
  for(let k=groups.length-1;k>=0;k--)if(groups[k].has(edge.a)||groups[k].has(edge.b)){
   groups[k].forEach(v=>people.add(v));groups.splice(k,1)
  }
  groups.push(people)
 }
 el('map').innerHTML=groups.sort((a,b)=>b.size-a.size).map(g=>{
  const pos={};[...g].sort().forEach((a,j)=>{const t=j*2*Math.PI/g.size;pos[a]=[92+59*Math.cos(t),63+44*Math.sin(t)]});
  const local=edges.filter(e=>g.has(e.a));
  let img='<svg style="min-width:0;width:100%;max-height:150px" viewBox="0 0 184 126">';
  for(const v of local){const [x,y]=pos[v.a],[u,w]=pos[v.b];img+='<line x1="'+x+'" y1="'+y+'" x2="'+u+'" y2="'+w+'" stroke="'+(v===q?'#ba621d':'#54808e')+'" stroke-width="3"/>'}
  for(const a of g){let [x,y]=pos[a];img+='<circle cx="'+x+'" cy="'+y+'" r="10" fill="'+([q.a,q.b].includes(a)?'#ba621d':'#0d655e')+'"><title>'+a+'</title></circle>'+ (g.size<=8?'<text style="fill:#163349" font-size="10" x="'+x+'" y="'+(y>63?y+18:y-11)+'" text-anchor="middle">'+a.slice(-4)+'</text>':'')}
  return '<div style="background:#edf3f3;border-radius:9px;padding:8px;text-align:center"><b>'+g.size+' agencies</b>'+img+'</svg>'+local.map(e=>'<button style="font-size:12px;padding:5px" onclick="go(cases['+cases.indexOf(e)+'])">'+e.a.slice(-4)+' ↔ '+e.b.slice(-4)+'</button>').join('')+'</div>'
 }).join('')
}
function draw(){
 const q=list[i],world=q.world,key=a=>world+'|'+a,ids=a=>org[key(a)]||[],a=q.a,b=q.b,group=[a,b],full=group.flatMap(ids),flag=q.support.length>0;
 overview(q);el('pos').textContent=(i+1)+' / '+list.length;el('truth').hidden=true;el('reveal').textContent='Show simulation answer';
 el('truth').textContent=world=='original'?'No network truth available for this dataset.':'Outcome · '+q.outcome+'  |  Left · '+q.types[0]+'  |  Right · '+q.types[1]+'  |  Network = simulated member. Isolated = individual incident without a coordinated network.';
 el('state').textContent=flag?'Proposed for review':q.gate?'Held back · insufficient independent evidence':'Held back · insufficient shared resources';
 el('info').textContent='Dataset '+world+' · '+full.length+' reports mentioning these agencies';
 let h=Math.max(240,66*q.tokens.length+30),mid=h/2;
 const rect=(x,y,w,fill,stroke)=>'<rect x="'+x+'" y="'+y+'" width="'+w+'" height="50" rx="10" fill="'+fill+'" stroke="'+stroke+'"/>',txt=(x,y,s,size=14)=>'<text x="'+x+'" y="'+y+'" text-anchor="middle" font-size="'+size+'">'+esc(s)+'</text>';
 let svg='<svg viewBox="0 0 1000 '+h+'" aria-label="Shared resources linking agencies" role="img">';
 if(!q.tokens.length)svg+=txt(500,mid,'No shared resource observed');
 q.tokens.forEach(([kind,id,count],j)=>{
 const y=(j+1)*h/(q.tokens.length+1),color=count>5?'#8499a7':'#73ddc8';
 svg+='<path d="M 242 '+mid+' C 300 '+mid+' 310 '+y+' 370 '+y+' M 630 '+y+' C 690 '+y+' 700 '+mid+' 758 '+mid+'" stroke="'+color+'" fill="none" stroke-width="2" '+(count>5?'stroke-dasharray="5 5"':'')+'/>'+rect(370,y-25,260,'#1c4055',color)+txt(500,y-3,id,13)+txt(500,y+14,count+' agencies'+(count>5?' · discounted':''),11);
 });
 group.forEach((ag,j)=>{const x=j?758:12;svg+=rect(x,mid-25,230,'#116157','#8cdccc')+txt(x+115,mid-3,ag,15)+txt(x+115,mid+14,ids(ag).length+' reports · '+new Set(ids(ag).map(id=>rows[id].district)).size+' districts',12)});
 el('diagram').innerHTML=svg+'</svg>';
 const more=cases.filter(v=>v.world==world&&v.support.length&&v!==q&&[v.a,v.b].some(t=>group.includes(t)));
 el('cluster').textContent=more.length?'Other direct proposals touching either agency ':'No other direct proposals touching these agencies';
 for(const v of more){const btn=document.createElement('button');btn.textContent=v.a+' ↔ '+v.b;btn.onclick=()=>{el('filter').value=world=='original'?'original':'suggested';reset();i=list.indexOf(v);draw()};el('cluster').appendChild(btn)}
 el('title').textContent=flag?'Three reports supporting this proposal':'Sample reports for comparison';
 const shown=flag?q.support:[ids(a)[0],ids(b)[0]].filter(Boolean);
 el('traces').innerHTML=shown.map(id=>{const r=rows[id];return '<article><small>'+esc(r.agency)+'<br>'+esc(r.district)+' · '+esc(r.date)+'</small><p>'+esc(r.statement)+'</p><div>'+esc(r.assertion)+' · '+esc(r.labels.join(', ')||'No evidence flag')+'</div><small>'+id+'</small></article>'}).join('');
 el('rest').innerHTML=full.map(id=>{const r=rows[id];return '<p><b>'+id+' · '+esc(r.agency)+' · '+esc(r.district)+'</b><br>'+esc(r.statement)+'<br><small>'+esc((neighbors[id]||[]).join(' · ')||'No proposed duplicate links')+'</small></p>'}).join('');
}
function reset(){const k=el('filter').value;list=cases.filter(modes[k]||(q=>q.outcome==k));i=0;draw()}
el('filter').onchange=reset;el('prev').onclick=()=>{i=(i+list.length-1)%list.length;draw()};el('next').onclick=()=>{i=(i+1)%list.length;draw()};el('reveal').onclick=()=>{el('truth').hidden=!el('truth').hidden;el('reveal').textContent=el('truth').hidden?'Show simulation answer':'Hide simulation answer'};reset()
</script></html>
