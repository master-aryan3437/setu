// District-level display. Map-only fictional supplements never enter inference.
const supplements={
 'SIM-FA32E972424':['Pune','The worker described receiving the job offer in Pune before leaving Satara.'],
 'SIM-463BF76C70C':['Pune','A recruiter offered warehouse work during a meeting in Pune.'],
 'SIM-3D74A6C295D':['Solapur','The initial offer was made at a meeting in Solapur.'],
 'SIM-B8E2DBA4693':['Dhule','The worker reported an offer at a Dhule recruitment event.'],
 'SIM-CF9C8B23135':['Kolhapur','The first recruitment meeting took place in Kolhapur.'],
 'SIM-F48E4EFA574':['Thane','The worker accepted an offer in Thane.'],
 'SIM-D449D6E4E67':['Satara','The offer was made at a Satara work placement event.'],
 'SIM-F9557F41815':['Pune','The worker described a recruitment interview in Pune.']
};
function hiring(r){
 const s=supplements[r.id];return r.recruitment||(s?{place:s[0],note:s[1],example:true}:null)
}
function locationInfo(r){const h=hiring(r);return h?field('Recruitment district',h.place)+field(h.example?'Added fictional note':'Source note',h.note):''}
const layers={route:'Transport',person:'Person matches',incident:'Journey matches',hire:'Recruitment',report:'Reports'};
function mapDefault(){return {layer:'route',area:'',key:'',filter:'',month:'',secondary:false,zoom:1,scope:[],label:'',showDemo:true}}
let geoState=mapDefault();
function mapSet(change){Object.assign(geoState,{key:''},change);draw()}
function mapScope(type,id){
 const a=geoState=mapDefault();
 if(type==='case'){
   const r=fromID(id);a.scope=[id];a.label=id;
   if(!r.incident.origin||!r.incident.destination)a.layer='report'
 }else{const v=links[id];a.scope=v.support.slice();a.label='Agency evidence · '+short(v.a)+' ↔ '+short(v.b);a.layer='report'}
 go('atlas')
}
function mapChoose(i){
 const pos=[$('mapCanvas').scrollLeft,$('mapCanvas').scrollTop];
 geoState.key=mapGroups[i].key;draw();
 const pick=document.querySelector('.geoPick.chosen'),box=document.querySelector('.geoList');
 if(pick)box.scrollTop=pick.getBoundingClientRect().top-box.getBoundingClientRect().top-65;
 $('mapCanvas').scrollLeft=pos[0];$('mapCanvas').scrollTop=pos[1];
 if(innerWidth<800)$('geoDetail').scrollIntoView({block:'start'})}
function geoZoom(delta){
 const box=$('mapCanvas'),svg=box.querySelector('svg'),x=(box.scrollLeft+box.clientWidth/2)/svg.clientWidth,y=(box.scrollTop+box.clientHeight/2)/svg.clientHeight;
 geoState.zoom=Math.min(3,Math.max(1,geoState.zoom+delta));svg.style.width=geoState.zoom*100+'%';
 box.scrollLeft=x*svg.clientWidth-box.clientWidth/2;box.scrollTop=y*svg.clientHeight-box.clientHeight/2;
}
let mapGroups=[];
function atlas(){
 const s=geoState,k=s.layer,pair=k==='person'||k==='incident',direct=k==='route',hire=k==='hire',map=sample.geo;
 const supported=new Set(links.filter(v=>v.review).flatMap(v=>v.support));
 const inScope=r=>!s.scope.length||s.scope.includes(r.id);
 const qualify=r=>(!s.month||xyz(r).date?.startsWith(s.month))&&(!s.filter||(s.filter==='trail'?supported.has(r.id):data.screen[r.id]===s.filter));
 const groups=new Map();let missing=0,count=0;
 function add(a,b,item){
   if(!map[a]||!map[b]){missing++;return}
   if(s.area&&a!==s.area&&b!==s.area)return;
   const key=a+'|'+b;
   if(!groups.has(key))groups.set(key,{key,a,b,items:[],name:a===b?a:a+(direct?' → ':' ↔ ')+b});
   groups.get(key).items.push(item);count++
 }
 if(pair){
   for(const p of data.matches[k]){
      const a=fromID(p[0]),b=fromID(p[1]);
      if((!s.secondary&&p[3]!=='review')||![a,b].some(r=>inScope(r)&&qualify(r)))continue;
      const ds=[a.district,b.district].sort();add(ds[0],ds[1],{reports:[a,b],p})
   }
 }else for(const r of rows.filter(r=>inScope(r)&&qualify(r))){
   const h=hiring(r),place=hire?(h?.example&&!s.showDemo?null:h?.place):r.district;
   if(direct)add(xyz(r).origin,xyz(r).destination,{reports:[r]});
   else add(place,place,{reports:[r]})
 }
 const all=mapGroups=[...groups.values()].sort((a,b)=>b.items.length-a.items.length||a.name.localeCompare(b.name));
 const sel=all.find(g=>g.key===s.key)||all[0],chosen=all.indexOf(sel);
 const displayed=all.slice(0,8);if(sel&&!displayed.includes(sel))displayed[7]=sel;
 const totals={};for(const g of all)for(const n of new Set([g.a,g.b]))totals[n]=(totals[n]||0)+g.items.length;
 const max=Math.max(1,...Object.values(totals)),labels=Object.keys(map),active=new Set(data.districts);
 const bounds=labels.map(n=>{
    const selArea=n===s.area,amount=totals[n]||0;
    const color=selArea?'#75cfc0':amount?'hsl(172 44% '+(93-25*amount/max)+'%)':active.has(n)?'#f6fafb':'#e1e8ec';
    return '<path d="'+map[n][2]+'" fill-rule="evenodd" stroke="#fff" stroke-width="1.5" fill="'+color+'" '+(active.has(n)?'class="region" onclick="mapSet({area:'+(selArea?"''":"'"+n+"'")+'})"':'')+'><title>'+esc(n)+' · '+(active.has(n)?amount+' in view':'Outside simulation')+'</title></path>'
 }).join('');
 function line(g){
   if(g.a===g.b)return '';
   const [x,y]=map[g.a],[u,v]=map[g.b],d=Math.hypot(u-x,v-y),bend=Math.min(d*.21,65);
   const cx=(x+u)/2+(v-y)/d*bend,cy=(y+v)/2-(u-x)/d*bend;
   const on=g===sel,color=on?'#ba4d10':'#166585';
   const path='M'+x+' '+y+' Q'+cx+' '+cy+' '+u+' '+v;
   const tag='<title>'+esc(g.name)+' · '+g.items.length+'</title>';
   const angle=Math.atan2(v-y,u-x)*180/Math.PI;
   return '<g class="geoArc" onclick="mapChoose('+all.indexOf(g)+')"><path d="'+path+'" stroke="transparent" fill="none" stroke-width="15"/><path d="'+path+'" stroke="'+color+'" fill="none" stroke-width="'+(on?4.6:2.6)+'" '+(direct?'':'stroke-dasharray="7 5"')+' opacity="'+(on?1:.63)+'"/>'+(direct?'<path d="M-7 -6 L8 0 L-7 6Z" fill="'+color+'" transform="translate('+((x+2*cx+u)/4)+' '+((y+2*cy+v)/4)+') rotate('+angle+')"/>':'')+tag+'</g>'
 }
 const arcs=displayed.filter(g=>g!==sel).map(line).join('')+(sel?line(sel):'');
 const points=[...active].map(n=>{
   const [x,y]=map[n],val=totals[n]||0,on=sel&&(sel.a===n||sel.b===n),color=on?'#ba4d10':val?'#0c5966':'#94a7b4';
   const action=(hire||k==='report')&&val?'mapChoose('+all.findIndex(g=>g.a===n)+')':"mapSet({area:'"+(s.area===n?'':n)+"'})";
   const dx=n==='Satara'?-14:n==='Sangli'?19:0;const dy=['Jalgaon','Nagpur','Sangli','Thane','Pune','Latur'].includes(n)?-19:29;
   return '<g class="geoPoint" onclick="'+action+'" transform="translate('+x+' '+y+')"><title>'+n+' · '+val+'</title><circle r="'+(val?14:5)+'" fill="'+color+'" stroke="white" stroke-width="2.6"/>'+(val?'<text y="4.5" fill="white" font-size="12.5">'+val+'</text>':'')+'<text class="geoLabel" x="'+dx+'" y="'+dy+'" fill="'+(on?'#a33d04':'#18384f')+'">'+n+'</text></g>'
 }).join('');
 const number=(n,noun)=>n+' '+noun+(n===1?'':'s');
 const svg='<svg style="width:'+s.zoom*100+'%" viewBox="10 0 800 640" aria-label="Maharashtra district map" role="img">'+bounds+arcs+points+'<g transform="translate(765,444)" fill="#577181"><text font-size="14" x="0" y="-10">N</text><path d="M0 0L-7 24L0 18L7 24Z"/></g></svg>';
 const filter=(label,key,items)=>'<label>'+label+'<select id="map_'+key+'" onchange="mapSet({'+key+':this.value})">'+items.map(([v,l])=>'<option value="'+esc(v)+'" '+(s[key]===v?'selected':'')+'>'+esc(l)+'</option>').join('')+'</select></label>';
 const months=[...new Set(rows.map(r=>xyz(r).date?.slice(0,7)).filter(Boolean))].sort();
 const filters=filter('District','area',[['','All districts'],...[...active].sort().map(n=>[n,n])])+filter('Journey month','month',[['','All dates'],...months.map(m=>[m,m])])+filter('Evidence','filter',[['','All reports'],['trail','Agency evidence trail'],['strong','Strong indicators'],['other','Other indicators'],['check wording','Check wording'],['no indicator','No indicator']])+
 (pair?'<label class="tick"><input type="checkbox" id="includeSecondary" '+(s.secondary?'checked':'')+' onchange="mapSet({secondary:this.checked})"> Include secondary</label>':hire?'<label class="tick"><input type="checkbox" id="includeDemo" '+(s.showDemo?'checked':'')+' onchange="mapSet({showDemo:this.checked})"> Include demo notes</label>':'');
 const caption=direct?'Arrows join reported endpoints. Actual roads and stops are unknown.':pair?'Dashed links join filing districts. A suggestion is not a confirmed match.':hire?'District of the reported offer. Added demo notes are labelled separately.':'District where the report was filed. Counts may include follow-ups.';
 const description=pair?'A pair is included when at least one report meets the filters. Both reports are shown.':direct?'Each count is a report. Repeat journeys can appear more than once.':hire?'Only sourced locations are displayed. Demo notes do not affect matching.':'Select a district to inspect the statements.';
 const list=all.map((g,i)=>'<button class="geoPick '+(g===sel?'chosen':'')+'" aria-pressed="'+(g===sel)+'" onclick="mapChoose('+i+')"><span>'+esc(g.name)+'</span>'+chip(g.items.length,g===sel?'orange':'grey')+'</button>').join('');
 function evidenceCardMap(r){
   const h=hiring(r),inc=xyz(r),support=links.filter(v=>v.review&&v.support.includes(r.id));
   return '<article class="geoSource"><div class="row">'+link(esc(r.id),caseGo(r.id))+chip(title(data.screen[r.id]),data.screen[r.id]==='strong'?'orange':'grey')+'</div><small>Filed in '+esc(r.district)+' · Journey '+when(inc.date)+'</small>'+
   (hire&&h?'<p class="geoNote"><b>'+(h.example?'Added fictional note':'Source note')+'</b><br>'+esc(h.note)+'</p>':'')+
   '<p lang="'+esc(r.language)+'">'+esc(r.statement)+'</p><small>'+esc([inc.origin||'Unknown',inc.destination||'Unknown'].join(' → '))+' · '+esc(inc.vehicle||'Vehicle unknown')+'</small>'+
   (inc.recruiter?'<small>Recruiter token · '+esc(inc.recruiter)+'</small>':'')+
   support.map(v=>link('Agency evidence · '+esc(short(v.a))+' ↔ '+esc(short(v.b)),netGo(v))).join('')+'</article>'
 }
 const evidence=sel?sel.items.map(({reports,p})=>'<div class="geoUnit">'+(p?btn('Compare pair · '+p[2].toFixed(3)+' · '+title(p[3]),pairGo(k,p),'','user'):'')+reports.map(evidenceCardMap).join('')+'</div>').join(''):empty('No matching reports. Try another district or reset the filters.');
 return head('Investigation map','Maharashtra · District-level view of fictional reports',(sel?briefBtn():'')+btn('Reset map','mapSet(mapDefault())')+makeNew())+
 '<div class="tabs geoTabs">'+Object.entries(layers).map(([id,n])=>btn(n,"mapSet({layer:'"+id+"'})",k===id?'on':'')).join('')+'</div>'+
 (s.scope.length?'<div class="notice">Focused on '+esc(s.label)+' · '+s.scope.length+' report(s) '+link('Show full register','mapSet({scope:[],label:""})'.replace('""',"''"))+'</div>':'')+
 '<div class="mapLayout"><section class="geoStage"><div class="geoFilters">'+filters+'</div><div class="mapPlane"><div class="geoStats"><b>'+count+'</b> '+(pair?'pair':'report')+(count===1?'':'s')+' · '+number(all.length,pair?'district pair':direct?'route':'district')+'</div><div class="geoZoom">'+btn('−','geoZoom(-.5)')+btn('+','geoZoom(.5)')+'</div><div id="mapCanvas">'+svg+'</div></div><div class="geoFoot"><div><b style="color:#ab480e">● Selected</b> &nbsp; <b style="color:#0c5966">● In view</b> &nbsp; ◼ Grey areas outside simulation</div><p>'+caption+' '+description+'</p><small>'+((pair||direct)?'Showing '+displayed.length+' of '+all.length+' groups. Select any group from the list. ':'')+(missing?missing+' reports lack location data in this scope. ':'')+'District markers are approximate.</small></div></section>'+
 '<section class="geoRail">'+bar(direct?'Reported routes':pair?'District pairs':'Districts',chip(all.length))+'<div class="geoList">'+list+'</div><div id="geoDetail">'+bar(sel?esc(sel.name):'Supporting evidence',chip(sel?number(sel.items.length,pair?'pair':'report'):'0','orange'))+'<div class="geoEvidence">'+evidence+'</div></div></section></div>'+
 '<details class="stack"><summary>Map sources and limits</summary><p>Illustrative geometry adapted from Guneet Narula’s Indian District Boundaries, with DataMeet contributors. Simplified for offline display. Names aligned with the Maharashtra Planning Department. No geocoding or live tracking. This map does not measure district risk.</p><small>github.com/guneetnarula/indian-district-boundaries · plan.maharashtra.gov.in/en/36-districts/</small><pre style="white-space:pre-wrap">'+esc(sample.license)+'</pre></details>'
}
