'use strict';
/* Searchable archive. The local export has no outcome labels for prospective hours. */
(()=>{
 const el=s=>document.getElementById(s);
 const saved=window.FX_SAVED===true;
 const local=saved||(!document.body.hasAttribute('data-public')&&(location.protocol==='file:'||['localhost','127.0.0.1','[::1]'].includes(location.hostname)));
 const esc=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
 const pc=x=>Number.isFinite(x)?(100*x).toFixed(2)+'%':'—';
 const n=x=>x.toLocaleString('en-GB');
 const pair=s=>s.slice(0,3)+'/'+s.slice(3);
 const DAY=86400000,H=3600000;
 const eat=t=>new Date(t+3*H).toISOString();
 const stamp=(t,e=true)=>Number.isFinite(t)?(e?eat(t):new Date(t).toISOString()).slice(0,16).replace('T',' '):'—';
 const sub=s=>'<span class="under">'+esc(s)+'</span>';
 const tag=(v,s='')=>'<span class="dTag '+s+'">'+esc(v)+'</span>';
 const marketSelect=id=>'<label>Market<select id="'+id+'"><option value="">All markets</option>'+['EURUSD','USDCAD','XAUUSD','AUDUSD','USDJPY'].map(s=>'<option value="'+s+'">'+pair(s)+'</option>').join('')+'</select></label>';
 function table(head,rows){
  if(!rows.length)return '<div class="deskEmpty">No entries for this selection.</div>';
  return '<div class="dScroller" tabindex="0"><table class="deskTable"><thead><tr>'+head.map(h=>'<th scope="col">'+esc(h)+'</th>').join('')+'</tr></thead><tbody>'+
   rows.map(row=>'<tr>'+row.map((s,j)=>'<td data-label="'+esc(head[j])+'"><div>'+s+'</div></td>').join('')+'</tr>').join('')+'</tbody></table></div>';
 }
 function save(name,fields,rows){
  const cell=x=>'"'+String(x??'').replaceAll('"','""')+'"';
  const body=[fields,...rows].map(r=>r.map(cell).join(',')).join('\r\n')+'\r\n';
  const u=URL.createObjectURL(new Blob(['\ufeff'+body],{type:'text/csv;charset=utf-8'}));
  const a=document.createElement('a');a.href=u;a.download=name+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(u),3000);
 }
 function tiles(arr){return '<div class="summary">'+arr.map(([a,b,c])=>'<div class="tile"><span>'+a+'</span><strong>'+b+'</strong><em>'+c+'</em></div>').join('')+'</div>'}
 const norm=r=>({s:r[0],feed:r[1],group:r[2],t:Date.parse(r[3]),day:eat(Date.parse(r[3])).slice(0,10),p:r[4],cut:r[5],base:r[6],schedule:r[7],reason:r[8],issued:r[9],high:Number.isFinite(r[4])&&Number.isFinite(r[5])&&r[4]>=r[5]});
 const issue=r=>({...norm([r.symbol,r.source||'MT5',({live:'Live',replay:'Reconstructed',reconstructed:'Reconstructed',missed:'Missed'})[r.kind],r.start,r.score??null,r.cutoff??window.FX_BOARD.cutoff[r.symbol],r.benchmark??null,'scheduled',r.reason||'scored',r.computed]),originalMissed:r.kind==='reconstructed'&&r.original_kind==='missed'});
 let stored=[],rolling=[],data=null,source=null,last='',page=0,all=[],loading=false;
 const message=s=>'<div class="deskEmpty">'+esc(s)+'</div>';
 const access='Historical probabilities and raw price reactions stay on the research computer. Open the local journal after running UPDATE.cmd.';
 el('history').innerHTML='<section class="box"><small>FORECAST REGISTER &nbsp; / &nbsp; EAT</small><h2>Every saved hourly forecast</h2>'+
  '<p>A probability describes the chance of a large move in either direction over the next six hours. The cutoff is the original 2024 threshold for that market. The hour rate is the historical frequency for that UTC weekday and hour. The 90-day retrospective rows fill the pre-journal gap; they are not on-time issues, missed observations, or trial inputs.</p>'+
  '<div id="recordTiles"></div><div id="recentThreshold" hidden></div><div id="sourceInfo" class="dMeta"></div><details><summary>How to read the register</summary><p>Training estimates the original cutoffs. Replays reconstruct what the model would have said from data available at the start. A live issue has an actual timestamp. The live log only runs with read-only demo access. A missed slot is never a forecast.</p><p>Threshold crossings count both data feeds separately. Distinct market hours count the same market and start once across feeds. Adjacent six-hour periods can overlap. The separate strike study is exploratory and has no effect on the scores.</p></details></section>'+
  '<section class="box"><div class="dFlex"><h2>Search the register</h2><button id="saveHits">Save all filtered rows</button></div>'+
  '<div class="hQuick"><button data-scope="all">Everything</button><button data-scope="high">Threshold crossings</button><button data-scope="live">Live issues</button><button data-scope="missed">Missed hours</button><button data-scope="today">Today</button><button data-scope="month">30 days</button><button data-scope="90days">Past 90 days</button></div>'+
  '<div class="deskControls">'+marketSelect('regPair')+
  '<label>Source<select id="regSource"><option value="">All sources</option>'+['Live','Reconstructed','Missed','90-day retrospective','2026 replay','2025 replay','Training','Other study'].map(x=>'<option>'+x+'</option>').join('')+'</select></label>'+
  '<label>Feed<select id="regFeed"><option value="">Both feeds</option><option>MT5</option><option>Dukascopy</option></select></label>'+
  '<label>Activity<select id="regActivity"><option value="">All records</option><option value="high">At or above cutoff</option><option value="low">Below cutoff</option><option value="none">Unscored</option></select></label>'+
  '<label>From EAT<input id="regFrom" type="date"></label><label>Through EAT<input id="regTo" type="date"></label>'+
  '<label>Rows<select id="regN"><option>10</option><option>5</option><option>25</option><option>50</option><option>100</option></select></label></div>'+
  '<div class="dMeta" id="matchCount"></div><div id="registerRows"></div><div id="navigate" class="dFlex dNav"></div></section>'+
  '<section class="box"><h2>Where the numbers come from</h2><div id="recordSources"></div>'+
  '<p><b>Live</b> means the model issued a score within two minutes of the start. The recorded time is the actual issue time. Missed hours stay empty. The earlier 21 December 2026 hours show when they were reconstructed. No historical crossing sent a message.</p>'+
  '<p><b>Coverage</b> includes 2024 training, the 2025 test year, a score-only retrospective fill from 23 September through 1 November 2026, November and part of December 2026 on two price feeds, and the local journal from 21 December. Retrospective rows use the fixed model and historical event calendar, and are not contemporaneous alerts or trial observations. The December 14–18 replay is counted once. A feed comparison is two measurements of the same time.</p>'+
  '<p>AUD/USD and USD/JPY are the fixed-model scores from a separate study. They have no approved cutoff or live feed. Training scores are in-sample. The crossing shortcut excludes training. Overlapping windows do not represent independent trades.</p>'+
  '<p>Only the fixed model is listed. Other model variants remain in the research archive. <a href="#study">See what happened at nearby strikes</a>.</p></section>';
 const inputs=['regPair','regSource','regFeed','regActivity','regFrom','regTo','regN'];
 const excluded=x=>!Number.isFinite(x.p);
 const color=x=>x.group==='Live'?'good':x.group==='Missed'?'warn':x.group==='Training'||x.group==='Reconstructed'||x.group==='90-day retrospective'?'violet':'';
 let excludeTraining=false;
 function show(){
  const [s,g,f,activity,from,to,k]=inputs.map(z=>el(z).value);
  const filtered=all.filter(x=>(!s||s===x.s)&&(!g||g===x.group)&&(!f||x.feed===f)&&
   (!from||x.day>=from)&&(!to||x.day<=to)&&(!excludeTraining||x.group!=='Training')&&
   (!activity||(activity==='high'?x.high:activity==='low'?!excluded(x)&&Number.isFinite(x.cut)&&!x.high:excluded(x))));
  const pages=Math.ceil(filtered.length/k);page=Math.max(0,Math.min(page,pages-1));
  const start=page*k,subset=filtered.slice(start,start+Number(k));
  el('matchCount').textContent=n(filtered.length)+' records · '+n(filtered.filter(x=>x.high&&x.group!=='Training').length)+' non-training crossings'+(filtered.some(x=>x.group==='Training')?' · '+n(filtered.filter(x=>x.high&&x.group==='Training').length)+' in training':'')+' · '+n(filtered.filter(excluded).length)+' without a score'+(excludeTraining?' · Training excluded':'');
  el('registerRows').innerHTML=table(['Market','Start → end EAT','Source','Probability','Cutoff','Gap','Hour rate','Classification'],subset.map(x=>[
   '<b>'+pair(x.s)+'</b>'+sub(x.feed),stamp(x.t)+' → '+stamp(x.t+6*H).slice(11)+(eat(x.t+6*H).slice(0,10)!==x.day?' +1d':'')+sub(stamp(x.t,false)+' UTC start'),
   tag(x.group,color(x))+(x.issued?sub((x.group==='Missed'?'Logged ':'Recorded ')+eat(Date.parse(x.issued)).slice(11,19)+' EAT'):''),
   '<b>'+pc(x.p)+'</b>',pc(x.cut),!excluded(x)&&Number.isFinite(x.cut)?((x.p>=x.cut?'+':'')+(100*(x.p-x.cut)).toFixed(2)+' pp'):'—',pc(x.base),
   (excluded(x)?tag('No score','warn'):x.cut==null?'Study only':x.high?tag('High','good'):'Below')+
   (excluded(x)?sub(x.reason):!['eligible','scheduled','training'].includes(x.schedule)?sub(x.schedule):'')
  ]));
  el('navigate').innerHTML='<span>'+(subset.length?n(start+1)+'–'+n(start+subset.length)+' of '+n(filtered.length):'0 rows')+'</span><div class="dInline"><button id="rHead">First</button><button id="rBack">Newer</button><button id="rNext">Older</button><button id="rLast">Last</button></div>';
  for(const [id,next] of [['rHead',0],['rBack',page-1],['rNext',page+1],['rLast',pages-1]]){
   el(id).disabled=next<0||next===page||next>=pages;
   el(id).onclick=()=>{page=next;show();el('matchCount').scrollIntoView({block:'start'})};
  }
  el('saveHits').disabled=!filtered.length;
  el('saveHits').onclick=()=>save('forecast-register',['market','feed','group','start_utc','end_utc','start_eat','end_eat','recorded_utc','probability','cutoff','gap_pp','hour_rate','crossed','schedule','status'],
   filtered.map(x=>[x.s,x.feed,x.group,new Date(x.t).toISOString(),new Date(x.t+6*H).toISOString(),eat(x.t).replace('Z','+03:00'),eat(x.t+6*H).replace('Z','+03:00'),x.issued,x.p,x.cut,excluded(x)||x.cut==null?'':100*(x.p-x.cut),x.base,excluded(x)||x.cut==null?'':x.high,x.schedule,x.reason]));
 }
 function select(which){
  inputs.slice(0,-1).forEach(i=>el(i).value='');
  excludeTraining=which==='high';
  if(excludeTraining)el('regActivity').value='high';
  if(which==='live'||which==='missed')el('regSource').value=which==='live'?'Live':'Missed';
  if(which==='today'||which==='month'||which==='90days'){
   const days=which==='today'?0:which==='month'?29:89;
   el('regTo').value=eat(Date.now()).slice(0,10);el('regFrom').value=eat(Date.now()-days*DAY).slice(0,10);
  }
  document.querySelectorAll('[data-scope]').forEach(e=>e.setAttribute('aria-pressed',String(e.dataset.scope===which)));
  page=0;show();
 }
 inputs.forEach(i=>el(i).onchange=()=>{
  if(i==='regSource'||i==='regActivity')excludeTraining=false;
  document.querySelectorAll('[data-scope]').forEach(e=>e.setAttribute('aria-pressed','false'));
  page=0;show();
 });
 document.querySelectorAll('[data-scope]').forEach(e=>e.onclick=()=>select(e.dataset.scope));
 function overview(){
  all=[...rolling,...stored].sort((x,y)=>y.t-x.t||x.s.localeCompare(y.s)||x.feed.localeCompare(y.feed));
  const live=rolling.filter(x=>x.group==='Live'),recovered=rolling.filter(x=>x.group==='Reconstructed'),
   miss=rolling.filter(x=>x.group==='Missed'||x.originalMissed);
  const base=all.filter(x=>!['Training','Other study'].includes(x.group));
  el('recordTiles').innerHTML=tiles([['Saved scores',n(all.filter(x=>!excluded(x)).length),'All sources, including training'],['Non-training crossings',n(base.filter(x=>x.high).length),n(new Set(base.filter(x=>x.high).map(x=>x.s+'@'+x.t)).size)+' distinct market hours'],['Issued live',n(live.length),live.length?'Latest '+stamp(live[0].t)+' EAT':'No live issues'],['Recovered',n(recovered.length),'Missed issues scored later'],['90-day retrospective',n(all.filter(x=>x.group==='90-day retrospective').length),'Not issued · research only'],['Missed on time',n(miss.length),miss.length?'Latest '+stamp(miss[0].t)+' EAT':'Since logging began']]);
  const panel=el('recentThreshold');
  panel.hidden=!local||(!rolling.length&&!stored.length);
  const crossings=base.filter(x=>x.high);
  const newest=crossings[0]?.t;
  const latest=crossings.filter(x=>x.t===newest);
  const lastLive=crossings.find(x=>x.group==='Live');
  const msg=lastLive?'Last live crossing at '+stamp(lastLive.t)+' EAT':data?'No recorded live crossing':'Live register unavailable';
  panel.innerHTML='<div class="dVerdict"><b>'+msg+'</b> · Model notifications off</div>'+
   (latest.length?'<p>Latest qualifying window · <b>'+stamp(newest)+' – '+stamp(newest+6*H)+' EAT</b></p>'+
   table(['Market','Origin','Feed','Forecast','Cutoff'],latest.map(x=>[pair(x.s),esc(x.group),esc(x.feed),pc(x.p),pc(x.cut)])):'');
  const groups=new Map();
  for(const x of all){const k=x.group+' · '+x.feed;if(!groups.has(k))groups.set(k,[]);groups.get(k).push(x)}
  el('recordSources').innerHTML=table(['Source and feed','EAT start dates','Rows','Scored','At cutoff or higher'],[...groups].map(([key,rows])=>[esc(key),rows.at(-1).day+' – '+rows[0].day,n(rows.length),n(rows.filter(x=>!excluded(x)).length),rows[0].cut==null?'—':n(rows.filter(x=>x.high).length)]));
  indicator();show();
 }
 function indicator(){
  if(saved){el('sourceInfo').textContent='Saved snapshot · Last feed check '+stamp(Date.parse(data?.time))+' EAT · Offline, no live connection';return}
  const state=!local?'Offline':!data?'Live register unavailable':Date.now()-Date.parse(data.time)>180000?'Feed stale':data.state==='verified'?'MT5 verified':data.state==='outside schedule'?'Outside session':'No current MT5 quotes';
  el('sourceInfo').textContent=!local?access:(source?'':'Historical archive unavailable. Run UPDATE.cmd. ')+state+(data?' · Last check '+stamp(Date.parse(data.time))+' EAT':'')+' · Private local records only';
 }
 function receive(v){
  data=v;const key=JSON.stringify((v?.rows||[]).map(r=>[r.symbol,r.start,r.kind,r.source,r.score,r.computed]));
  if(key!==last){last=key;rolling=(v?.rows||[]).map(issue);overview()}else indicator();
 }
 window.addEventListener('fxissues',e=>receive(e.detail));

 const plain=x=>x!=null&&x!==''?esc(x):'—';
 const price=x=>x!==''?Number(x).toFixed(5):'—';
 const shares=(k,ci,total)=>'<b>'+k+'/'+total+' · '+pc(k/total)+'</b>'+sub('95% '+pc(ci[0])+' to '+pc(ci[1]));
 function study(){
  const host=el('archiveStudy')||el('study');
  if(!source){host.innerHTML=message(local?'The local study is unavailable. Run UPDATE.cmd to check it.':access);return}
  const st=source.study,pairs=Object.keys(st.summary);
  host.innerHTML='<section class="dHero"><div><small>EXPLORATORY &nbsp; / &nbsp; RESEARCH ONLY</small><h2>Do nearby strikes attract price?</h2><p>'+st.records+' candidate pair dates · '+st.details.length+' paired windows · '+st.dates+' distinct dates</p></div><div class="dCut"><b>Withheld</b><span>Excluded from forecast reports</span></div></section>'+
   '<section class="box"><h2>First touch before the New York cut</h2><p>Each comparison starts with one high forecast per pair and expiry date. The nearest published strike competes against a mirror price equally far from the bid on the other side. Both have the same time available.</p>'+
   table(['Market','Listed strike','Mirror','Difference','Both','Strike only','Mirror only','Neither'],pairs.map(s=>{
    const m=st.summary[s].overall;
    return [pair(s),shares(m.strike,m.strikeCI,m.n),shares(m.mirror,m.mirrorCI,m.n),(m.gapPP>0?'+':'')+m.gapPP.toFixed(2)+' pp',m.both,m.onlyStrike,m.onlyMirror,m.neither];
   }))+'<div class="callout"><b>Insufficient evidence to use strikes.</b> EUR/USD had one extra strike-only contact. All 22 usable USD/CAD comparisons came from 2025. Price touched both sides in many windows. Contact alone says nothing about a tradable reversal.</div>'+
   '<p class="dMeta">Wilson intervals describe each touch share separately. The two prices share the same path. Some dates also share news across pairs. This is a descriptive comparison with no significance test.</p></section>'+
   '<section class="box"><h2>What happened after contact?</h2>'+
   table(['Pair and level','Touches','Bounce','Through','Unresolved','Ambiguous','Cut shortened'],pairs.flatMap(s=>['strike','mirror'].map(k=>{
    const x=st.summary[s].overall,r=x.reactions[k];
    return [pair(s)+' · '+k,x[k],...['Bounce','Through','Unresolved','Ambiguous','Short follow-up'].map(y=>r[y]||0)]
   })))+'<p>Touch means entering a one-pip zone around the level. Over the following 30 minutes, a five-pip move back toward the starting side first counts as a bounce. Moving five pips through first counts as a breakthrough. Measurement stops at the cut. An unknown order of moves inside a candle stays ambiguous.</p>'+
   '<details><summary>Sample by year and reasons for exclusions</summary>'+
   table(['Pair','Feed','2025 or 2026','Windows','Strike touches','Mirror touches'],pairs.flatMap(s=>Object.entries(st.summary[s].byYear).map(([year,x])=>[pair(s),year==='2025'?'Dukascopy':'MT5',year,x.n,x.strike,x.mirror])))+
   table(['Screening reason',...pairs.map(pair)],[...new Set(pairs.flatMap(s=>Object.keys(st.summary[s].audit)))].map(v=>[esc(v),...pairs.map(s=>st.summary[s].audit[v]||0)]))+
   '<p>Only the first high, six-hour window containing the cut and starting after publication was eligible. Near means within the original 1.5× volatility distance. Already-inside starts and mirrors overlapping listed zones were excluded. All selected paths were complete. The 2026 sample covers November and December only.</p></details></section>'+
   '<section class="box"><div class="dFlex"><h2>Inspect a date</h2><button id="saveStudy">Save selection CSV</button></div>'+
   '<div class="deskControls"><label>Pair<select id="studyPair"><option value="">Both markets</option><option value="EURUSD">EUR/USD</option><option value="USDCAD">USD/CAD</option></select></label>'+
   '<label>Observation<select id="studyDay"></select></label></div><div id="auditDay"></div></section>'+
   '<section class="box"><h2>Study records</h2><p>We checked 77 source images and 12 text reports. Seven dates lacked a same-day source. The boards were saved after publication and some may have been edited. Their historical timestamps do not prove we received them in real time.</p>'+
   '<p>Only the nearest eligible price is compared with a mirror. The other nearby strikes share its path and are descriptive. No forward trial data were used. A fresh study is required before any forecast could use this result.</p>'+
   '<div class="links"><a href="PROTOCOL_expiry_research.md">Study rules</a><a href="expiry_registration.json">Registration</a><a href="private/study/selection.csv">All screening rows</a><a href="private/study/selection_lock.json">Selection hash</a><a href="private/study/paired_paths.csv">Paired paths</a><a href="private/study/nearby_levels.csv">All nearby levels</a></div></section>';
  function choices(){
   const a=st.details.filter(r=>!el('studyPair').value||r.symbol===el('studyPair').value).sort((r,s)=>s.date.localeCompare(r.date)||r.symbol.localeCompare(s.symbol));
   el('studyDay').innerHTML=a.map((r,i)=>'<option value="'+i+'">'+r.date+' · '+pair(r.symbol)+'</option>').join('');
   el('saveStudy').onclick=()=>save('strike-reaction-pairs',Object.keys(a[0]),a.map(r=>Object.values(r)));
   el('studyDay').onchange=()=>{
    const r=a[+el('studyDay').value];
    const near=st.nearby.filter(q=>q.date===r.date&&q.symbol===r.symbol);
    const cmp=val=>val?stamp(Date.parse(val)).slice(11):'—';
    const label=r.symbol==='EURUSD'?'EUR/USD':'USD/CAD';
    el('auditDay').innerHTML='<div class="dVerdict"><b>'+label+' · '+r.date+'</b>'+pc(r.score)+' · '+cmp(r.start)+' EAT start · Cut '+cmp(r.cut)+' EAT · Bid '+price(r.bid)+' · Expansion '+Number(r.move_pips).toFixed(1)+' pips</div>'+
    table(['Price type','Level','Touch EAT','Reaction','Minutes to resolution','Back, pips','Through, pips'],['strike','mirror'].map(k=>[
      k==='strike'?'Listed':'Mirror',price(r[k]),cmp(r[k+'_touch']),plain(r[k+'_reaction']),plain(r[k+'_resolution_min']),plain(r[k+'_mfe_pips']),plain(r[k+'_mae_pips'])
    ]))+
    '<h3>All nearby published strikes</h3>'+table(['Level','Distance, pips','Touch EAT','Reaction','Role'],near.map(q=>[price(q.level),(q.offset_pips>0?'+':'')+q.offset_pips.toFixed(1),cmp(q.touch),plain(q.reaction),q.selected?'Primary':'Context only']))+
    '<p class="dMeta">Excursions are measured from the level over subsequent minutes. Prices are bids. A touch time identifies the start of the one-minute candle. <a href="'+esc(r.source)+'" target="_blank" rel="noreferrer">Dated InvestingLive source</a></p>';
   };
   el('studyDay').onchange();
  }
  el('studyPair').onchange=choices;choices();
 }
 function fetchArchive(){
  if(!local||loading)return;
  if(saved){source=window.FX_RECORDS;stored=source.rows.map(norm);overview();study();return}
  loading=true;
  const js=document.createElement('script');
  js.src='./private/prediction_archive.js?t='+Date.now();
  js.onerror=js.onload=()=>{
   const item=window.FX_RECORDS;window.FX_RECORDS=null;loading=false;js.remove();
   if(item?.schema===1&&item?.scope==='research-archive'&&Array.isArray(item.rows)&&item.study&&item.model==='473d7fa940ad1ed90c79aad520502752d775406eba695863d3897ed695703087'){
    source=item;stored=source.rows.map(norm);
   }
   overview();study();
  };
  document.head.append(js);
 }
 select('all');receive(window.FX_GET_ISSUES?.());study();fetchArchive();
 el('refresh').addEventListener('click',fetchArchive);
 document.addEventListener('click',e=>{
  if(e.target.closest('[data-all-high]'))select('high');
  if(e.target.closest('[data-all-predictions]'))select('all');
 });
})();
