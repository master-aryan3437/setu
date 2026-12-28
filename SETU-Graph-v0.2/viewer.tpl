<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>SETU • Graph comparison</title>
<style>
*{box-sizing:border-box}body{margin:0;font:15px/1.5 system-ui,sans-serif;background:#eff3f5;color:#123146}header{background:#102d42;color:#dce8f2;padding:17px 5%;display:flex;align-items:center;gap:18px;flex-wrap:wrap}header b{font-size:23px;letter-spacing:5px;color:white}header small{margin-left:auto;color:#85ddd2;letter-spacing:2px}main{max-width:1150px;margin:auto;padding:24px}h1{font-size:30px;letter-spacing:-1px;margin:0 0 6px}p{margin:6px 0 12px}nav{display:flex;align-items:center;gap:10px;flex-wrap:wrap}select,button{font:inherit;cursor:pointer;border:1px solid #bbd1d9;padding:10px;border-radius:7px;color:#133c50;background:white}button:hover{background:#d5ebe8}.tiles,#reports{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:18px 0}.tiles div,article,section{background:white;border-radius:12px;border:1px solid #d8e2e7;padding:15px}.tiles b{font-size:22px;display:block}.tiles small,article small{color:#436477}.dark{background:#113248;color:white;margin:15px 0;overflow:auto}.dark b{color:#74ddca}svg{min-width:660px;width:100%;display:block}text{fill:white;font:14px system-ui}#reports{grid-template-columns:repeat(3,1fr)}article{border-top:4px solid #15796d}article div{color:#116459;font-size:13px}summary{font-weight:600;cursor:pointer}#why{color:#ffc47c}#pos{margin-left:auto}#verdict{background:#fff1dc;padding:10px;margin-top:12px;border-radius:6px}footer{color:#446275;font-size:13px;margin-top:18px}h2{font-size:18px} @media(max-width:760px){main{padding:12px}.tiles{grid-template-columns:1fr 1fr}#reports{grid-template-columns:1fr}}
</style><header><b>SETU</b> Knowledge Graph V0.2 <small>FICTIONAL CASE LAB</small></header>
<main><h1>Network review · V0.1 → V0.2</h1>
<p>Each line connects two agency tokens through an observed resource. A suggested link needs verification. It does not establish trafficking.</p>
<nav><select id="set" aria-label="Dataset"><option value="final">Final 24 simulations</option><option value="final1">Final · familiar wording</option><option value="final2">Final · alternate wording</option><option value="final3">Final · sector noise</option><option value="confirm">Earlier safeguard test</option><option value="locked">Earlier 12 simulations</option><option value="heldout">Fresh cases</option><option value="alternate">New wording</option><option value="noise">New wording + sector noise</option><option value="original">Original four · development</option><option value="fresh">More cases · development</option><option value="wording">Reworded · development</option></select></nav><div id="tiles" class="tiles"></div>
<nav><select id="mode" aria-label="Outcome"></select><button id="back">←</button><button id="next">→</button><span id="pos"></span></nav>
<div id="verdict"></div><section class="dark"><div id="out"></div><div id="svg"></div><div id="why"></div><div id="detail"></div></section>
<h2 id="heading"></h2><div id="reports"></div><section><details><summary>Review all statements from these agencies</summary><div id="all"></div></details></section>
<footer>The tiles compare V0.1 with the V0.2 primary queue. Only simulated reports. The audit covers true links and proposals by either version. The graph score is a rule weight, not a probability. An individual complaint remains reviewable even when the network proposal is withheld.</footer></main>
<script>
const {audit,totals,agencies}=DATA_HERE;
const el=k=>document.getElementById(k),esc=x=>String(x??'—').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;'),leg=x=>['routine','busy','denial'].includes(x);
let list=[],i=0,filters=[];
const modes=[['Recovered links',q=>q.true&&!q.old&&q.new],['False alerts removed',q=>!q.true&&q.old&&!q.new],['Legitimate agencies flagged by V0.2',q=>q.new&&q.types.some(leg)],['Isolated incidents flagged by V0.2',q=>q.new&&q.types.includes('isolated')],['All incorrect links V0.2',q=>q.new&&!q.true],['Missed links V0.2',q=>!q.new&&q.true],['Lost true links',q=>q.true&&q.old&&!q.new],['Secondary queue',q=>q.extended&&!q.new],['All pairs in audit',q=>true]];
function change(){
 const k=el('set').value,T=totals[k],pool=audit.filter(q=>q.cohort===k||q.set===k);
 el('tiles').innerHTML=[['detected','networks','Networks found'],['exact','networks','Exact membership'],['legitimate_flagged','legitimate_agencies','Legitimate agencies flagged'],['isolated_flagged','isolated_agencies','Isolated group agencies flagged']].map(([a,b,t])=>'<div><small>'+t+'</small><b>'+T.v1[a]+' → '+T.primary[a]+'</b>out of '+T.primary[b]+'</div>').join('');
 filters=modes.map(([name,test])=>[name,pool.filter(test)]).filter(x=>x[1].length);
 el('mode').innerHTML=filters.map(([name,items],j)=>'<option value="'+j+'">'+name+' ('+items.length+')</option>').join('');el('mode').value='0';reset()
}
function reset(){list=filters[+el('mode').value][1];i=0;draw()}
function draw(){
 const q=list[i],side=[q.a,q.b],t=q.info;
 el('pos').textContent=(i+1)+' / '+list.length;
 el('verdict').textContent='Simulation '+q.world+' · '+q.types.join(' / ')+' · '+(q.true?'Same planted network':'No coordinated link between these agencies');
 el('out').innerHTML='<b>V0.1 '+(q.old?'suggested':'held back')+' → V0.2 '+(q.new?'primary review':q.extended?'secondary only':'held back')+'</b>';
 let h=Math.max(190,65*t.tokens.length+28),m=h/2;
 const txt=(x,y,s)=>'<text x="'+x+'" y="'+y+'" text-anchor="middle">'+esc(s)+'</text>',box=(x,y,w,c)=>'<rect x="'+x+'" y="'+y+'" width="'+w+'" height="50" rx="9" fill="'+c+'"/>';
 let svg='<svg viewBox="0 0 1000 '+h+'" role="img" aria-label="Agency connections">';
 t.tokens.forEach(([k,id,n,w],j)=>{let y=(j+1)*h/(t.tokens.length+1);svg+='<path d="M220 '+m+' L350 '+y+' M650 '+y+' L780 '+m+'" stroke="#81d7c6" stroke-width="'+(1+w*2)+'" fill="none"/>'+box(350,y-25,300,'#295069')+txt(500,y-3,id)+txt(500,y+15,n+' agencies · weight '+w.toFixed(2))});
 if(!t.tokens.length)svg+=txt(500,m,'No shared resource');
 side.forEach((a,j)=>{let x=j?780:0;svg+=box(x,m-25,220,'#117268')+txt(x+110,m-2,a)+txt(x+110,m+16,(agencies[q.world+a]||[]).length+' reports')});
 el('svg').innerHTML=svg+'</svg>';el('why').textContent=q.extended&&!q.new?'Secondary only · fewer than two estimated sources on one side':t.reason;
 el('detail').textContent='Score '+t.score.toFixed(2)+' · estimated sources '+(t.source_counts||[]).join(' / ')+' · resources '+t.resource.toFixed(2)+' + evidence '+t.evidence.toFixed(2)+' + context '+t.context.toFixed(2)+' · '+(t.community?'same':'different or absent')+' Louvain community · closest trips '+(t.days??'unknown')+' days apart';
 const rows=side.flatMap(a=>agencies[q.world+a]||[]),picked=rows.filter(r=>t.support.includes(r.id));
 const article=r=>'<article><small>'+esc(r.agency)+' · '+esc(r.district)+'<br>'+esc(r.date)+' · '+esc(r.id)+'</small><p>'+esc(r.statement)+'</p><div>'+esc(r.screen)+' · '+esc(r.labels.join(', ')||'no evidence label')+'</div><small>Person bucket '+esc(r.person)+'<br>Journey bucket '+esc(r.incident)+'</small></article>';
 el('heading').textContent=picked.length?'Candidate evidence sample · date order':'No qualifying set of three reports';
 el('reports').innerHTML=picked.sort((a,b)=>String(a.date).localeCompare(String(b.date))).map(article).join('');
 el('all').innerHTML=rows.map(article).join('')
}
el('set').onchange=change;el('mode').onchange=reset;el('back').onclick=()=>{i=(i+list.length-1)%list.length;draw()};el('next').onclick=()=>{i=(i+1)%list.length;draw()};change()
</script></html>
