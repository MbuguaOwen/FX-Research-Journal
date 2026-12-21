'use strict';
const H=window.FX_HISTORY,id=x=>document.getElementById(x),all=s=>[...document.querySelectorAll(s)];
const fmt=(a,n=3)=>Number(a).toFixed(n),pct=a=>fmt(100*a,1)+'%',num=a=>Number(a).toLocaleString('en-US'),pair=s=>s.slice(0,3)+'/'+s.slice(3);
const pval=p=>+p>0&&+p<.0001?'<0.0001':fmt(p,4);
const esc=v=>String(v??'').replace(/[&<>"']/g,k=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[k]));
const eat=d=>d?new Date(d).toLocaleString('en-GB',{timeZone:'Africa/Nairobi',year:'numeric',month:'short',day:'numeric',hour:'2-digit',minute:'2-digit',hour12:false})+' EAT':'Unavailable';
const table=(head,list,cl='')=>'<div class="scroll '+(list.length>22?'large':'')+'" tabindex="0"><table class="'+cl+'"><thead><tr>'+head.split('|').map(t=>'<th>'+t+'</th>').join('')+'</tr></thead><tbody>'+list.map(r=>'<tr>'+r.map(d=>'<td>'+d+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>';
const box=(t,body,sub='',control='')=>'<section class="box"><div class="cardhead"><h2>'+t+'</h2>'+control+'</div>'+(sub?'<div class="hint">'+sub+'</div>':'')+body+'</section>';
const tiles=rows=>'<div class="summary">'+rows.map(r=>'<div class="tile"><span>'+r[0]+'</span><strong>'+r[1]+'</strong><em>'+r[2]+'</em></div>').join('')+'</div>';
const badge=(v,cl='')=>'<span class="badge '+cl+'">'+esc(v)+'</span>';
const options=(arr)=>arr.map(k=>'<option>'+esc(k)+'</option>').join('');
const sel=(key,arr,label)=>'<select id="'+key+'" aria-label="'+label+'">'+options(arr)+'</select>';
const market=['USD/CAD','EUR/USD','XAU/USD'],toSym=s=>s.replace('/','');
const names={'overview':'Overview','forecasts':'Live forecasts','history':'All predictions','study':'Strike study','expiries':'Daily expiries','alerts':'Alerts','results':'Calendar study','tests':'Exploration ledger','archive':'Research archive','ops':'Operations','protocol':'Protocol'};
function route(){
 let key=location.hash.slice(1);if(!Object.hasOwn(names,key))key='overview';
 all('.page').forEach(p=>p.hidden=p.id!==key);
 all('nav a').forEach(a=>{if(a.hash==='#'+key)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current')});
 id('title').textContent=names[key];document.title=names[key]+' · FX Research Journal';window.scrollTo(0,0);
}
const local=(!document.body.hasAttribute('data-public')&&(location.protocol==='file:'||['localhost','127.0.0.1','[::1]'].includes(location.hostname)));
let privateState=null,chosen=market[0],screen='extended',archiveFilter='All';
function overview(){
 const x=privateState,h=H.paired.filter(a=>a.screen==='extended'&&a.instrument===toSym(chosen)),v=h[0];
 const values=H.months.filter(r=>r.instrument===toSym(chosen)).sort((a,b)=>a.month_utc.localeCompare(b.month_utc)),max=Math.max(...values.map(m=>+m.alerts));
 const bars='<div class="timeline" role="img" aria-label="2025 qualifying forecast counts by month">'+values.map((m,i)=>'<div class="month" title="'+m.month_utc+' · '+m.alerts+' of '+m.eligible_hours+'"><div class="column">'+m.alerts+'<i style="height:'+Math.round(m.alerts/max*136)+'px"></i></div><span>'+('Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ')[i])+'</span></div>').join('')+'</div>';
 const q=H.paired.filter(r=>r.screen==='extended'&&r.metric==='AUC');
 id('overview').innerHTML='<div class="todayView" id="nowOverview"></div><details class="box startGuide"><summary>How the journal works and how to refresh it</summary><ol><li><a href="#forecasts">Live forecasts</a> shows the six-hour probability for EUR/USD, USD/CAD and gold. The model uses finished bid minutes and known release times. A higher probability gives no buy or sell direction.</li><li><a href="#history" data-all-predictions>All predictions</a> separates issued, reconstructed, training and missed hours. Filter by date, market or feed, or <a href="#history" data-all-high>view crossings</a>.</li><li><a href="#study">Strike study</a> compares published levels with equally distant prices. Candidate levels stay out of forecasts. The <a href="#expiries">expiry archive</a> preserves the original source facts.</li><li>On the research PC, double-click <b>UPDATE.cmd</b> in this folder. The command opens the verified terminal once if closed and checks investor access. Leave it signed in and the computer awake. Refresh in this page only reloads existing files.</li></ol><p class="dMeta">Log-only research. The trial is on hold. No orders or model notifications.</p></details>'+tiles([['Trial clock',x?esc(x.trial):'On hold','V2 and v3 unapproved'],['2025 paired hours',num(v.paired),chosen+' · extended exclusions'],['Model AUC',fmt(v.model),'Hour baseline '+fmt(v.benchmark)],['Exploration',num(H.family.length),'Historical comparisons']])+
 '<div class="twin">'+box('Historical threshold crossings',bars,'2025 · complete windows only. Each qualifying hour counts once. No notifications were sent.',sel('ticker',market,'Select market'))+
 box('Journal status','<div class="stack">'+(x?'<div>Minute recorder '+badge(x.monitor?'Healthy at check':'Check feed',x.monitor?'green':'amber')+'</div><div>Sealed archive '+badge(x.pending.length?x.pending.length+' files pending':'No current gaps',x.pending.length?'amber':'green')+'</div>':'<div>Published view '+badge('Historical only')+'</div>')+'<a href="#alerts">Live alerts and recent crossings <span>&#8594;</span></a><a href="#ops">Monitoring and history <span>→</span></a><a href="#archive">Previous research <span>→</span></a><a href="#protocol">Proposed protocol <span>→</span></a></div>','EUR/USD and USD/CAD were chosen after reviewing 2025. Both still need prospective evidence.')+'</div>'+
 box('Outside major releases',table('Market|Paired hours|Model AUC|Hour AUC|AUC difference|95% interval|Holm p',q.map(r=>[pair(r.instrument),num(r.paired),'<b>'+fmt(r.model)+'</b>',fmt(r.benchmark),signed(r.difference),fmt(r.difference_lo)+' to '+fmt(r.difference_hi),esc(pval(r.holm_p))]))+
 '<p>All three paired intervals include zero. The historical AUC includes substantial time-of-week information.</p>','The extended screen excludes eleven categories of scheduled releases and policy announcements.','<a href="#results">Detailed estimates →</a>')+
 '<div class="callout">These 2025 results use the original hour-only benchmark. <a href="#protocol">Draft v3</a> compares both FX pairs with a 2024 rate trained on non-release hours. The sole decision would be at week 24.</div>';
 id('ticker').value=chosen;id('ticker').onchange=e=>{chosen=e.target.value;overview()};
 window.dispatchEvent(new Event('journaloverview'));
}
const signed=(z,k=3)=>(+z>0?'+':'')+fmt(z,k);
function resultPanel(){
 const a=H.paired.filter(r=>r.screen===screen);
 function tab(metric){
 const rows=a.filter(x=>x.metric===metric),is=metric==='AUC',conv=is?v=>fmt(v):pct;
 function ci(r,k){return '<b>'+conv(r[k])+'</b><span class="sub">'+conv(r[k+'_lo'])+' to '+conv(r[k+'_hi'])+'</span>'}
 function gap(r){const c=v=>is?signed(v):signed(100*v,1)+' pp';return c(r.difference)+'<span class="sub">'+c(r.difference_lo)+' to '+c(r.difference_hi)+'</span>'}
 return box(is?'AUC on identical hours':'Top-decile precision',table('Market|Pairs|'+(is?'Expansions':'Hits · model / hour')+'|Model|Hour benchmark|Difference|Raw p|Holm p',rows.map(r=>[pair(r.instrument),num(r.paired),is?num(r.expansions):r.model_hits+' / '+r.hour_hits+' of '+r.top_n,ci(r,'model'),ci(r,'benchmark'),gap(r),esc(pval(r.raw_p)),esc(pval(r.holm_p))])),
 is?'Each cell includes its paired-sample estimate and a 95% interval. Ties receive half credit.':'Top 10% rounded up, ranked independently after exclusions. Ties go to earlier starts. Differences in percentage points.');
 }
 const dates=H.releases.map(r=>[esc(r.release),esc(r.screen),r.utc.slice(0,10),r.utc.slice(11,16),r.eat.slice(11,16),'<a href="'+esc(r.source)+'" rel="noreferrer" target="_blank">Official source</a>']);
 id('results').innerHTML=box('2025 exclusion rules','<div class="filters"><button id="core" class="'+(screen==='core'?'active':'')+'">Core releases</button><button id="extended" class="'+(screen==='extended'?'active':'')+'">Extended calendar</button></div><p>Exclude six-hour windows containing US payrolls, CPI or an FOMC decision.'+(screen==='extended'?' Also exclude ECB, BoE and BoC decisions, Canadian jobs and CPI, ISM manufacturing and services, and US advance retail sales.':'')+'</p><p class="muted">Frozen 2024 model and weekday-by-hour lookup. Both methods exclude the same 28 unsupported USD/CAD hours. The release time must fall at or after the start and before the end.</p>')+
 tab('AUC')+tab('precision')+box('Support and uncertainty',table('Market|Original|Event exclusions|No lookup|Matched|Top 10% each|Shared picks',a.filter(x=>x.metric==='AUC').map(x=>[pair(x.instrument),num(x.original),x.event_excluded,x.unsupported,num(x.paired),x.top_n,x.top_overlap]))+
 '<p class="muted">10,000 paired resamples of 53 ISO weeks. Intervals condition on the original ranking membership and are unadjusted. Holm values disclose historical exploration only. They do not decide the proposed trial. Scheduled times include retrospective revisions.</p><details><summary>113 dated releases and official source links</summary>'+table('Category|Screen|Date|UTC|EAT|Reference',dates,'text')+'</details><div class="links"><a href="data/non_event_comparison.csv">All intervals</a><a href="data/release_calendar.csv">Calendar CSV</a><a href="data/scope.md">Methods</a></div>');
 for(const k of ['core','extended'])id(k).onclick=()=>{screen=k;resultPanel()};
}
function comparisons(){
 const stages=[...new Set(H.family.map(r=>r.stage))].sort(),markets=[...new Set(H.family.map(r=>r.instrument))].sort();
 id('tests').innerHTML=box('246 historical comparisons','<p>49 original one-sided AUC randomization tests and 197 reconstructed, two-sided week-jackknife tests. Holm was applied once to the unadjusted p-values. These numbers document prior exploration. No row qualifies a model or determines the trial decision. An effect below zero favors the reference. Brier reduction is reference loss minus model loss.</p><div class="filters">'+sel('stage',['All stages',...stages],'Research stage')+sel('symbol',['All instruments',...markets],'Market')+'<input type="search" id="search" placeholder="Find method, metric or ID" aria-label="Search comparisons"></div><div id="records"></div><div class="links"><a href="data/comparisons_holm.csv" download>Full ledger</a><a href="data/comparison_inventory.md">Inventory and limits</a></div>');
 function fill(){
 const spec=H.family.filter(r=>(id('stage').selectedIndex===0||r.stage===id('stage').value)&&(id('symbol').selectedIndex===0||r.instrument===id('symbol').value)&&Object.values(r).join(' ').toLowerCase().includes(id('search').value.trim().toLowerCase()));
 id('records').innerHTML='<p class="muted">'+spec.length+' of 246 shown. Filtering preserves the original adjustments.</p>'+table('ID|Market|Stage|Metric|Method|Reference|Effect|Raw p|Holm p',spec.map(r=>[r.comparison_id,pair(r.instrument),esc(r.stage),esc(r.metric),esc(r.method)+'<span class="sub">'+esc(r.target)+'</span>',esc(r.reference),signed(r.effect,4),esc(pval(r.raw_p)),esc(pval(r.holm_p))]),'family');
 }
 all('#tests select,#tests input').forEach(e=>e.oninput=fill);fill();
}
function archive(){
 const x=privateState,list=x?x.links:[],groups=['All',...new Set(list.map(r=>r.section))];
 const links=list.filter(r=>archiveFilter==='All'||r.section===archiveFilter).sort((a,b)=>b.modified.localeCompare(a.modified));
 const localLinks=x?box('Local reports and logs','<div class="filters">'+sel('archiveSelect',groups,'Filter local logs')+'</div>'+table('Section|Open on this computer|File|Last modified',links.map(l=>[esc(l.section),'<a href="'+esc(l.uri)+'" target="_blank" rel="noreferrer">'+esc(l.label)+'</a>',l.format,eat(l.modified)]),'text'),'Original files stay on this computer. Private links and current logs are excluded from the repository.'):'';
 const qa=H.annual.filter(r=>r.method==='model');
 id('archive').innerHTML=localLinks+box('14–18 December 2026 · archived replay',table('Market|Feed|Forecasts|Scored|Censored|Expansions|Crossings',H.replay.filter(r=>r.scope==='all').map(r=>[pair(r.instrument),r.feed,r.forecasts,r.resolved,r.censored,r.expansions,r.would_alert]),'text'),'Reconstructed UTC-hour forecasts. A missing future minute permanently censors the outcome.')+
 box('2025 · annual rankings',table('Market|Bucket|Hours|Expansions|Precision|Recall',qa.map(r=>[pair(r.instrument),r.top_pct+'%',r.selected,r.hits,pct(r.precision_estimate),pct(r.recall_estimate)]))+
 '<details><summary>Static comparison history</summary>'+table('Market|Method|Top|Precision|Recall',H.annual.filter(x=>x.method!=='model').map(r=>[pair(r.instrument),esc(({A:'Hour',B:'Event day',B_window:'Timing'})[r.method]),r.top_pct+'%',pct(r.precision_estimate),pct(r.recall_estimate)]),'text')+'</details>')+
 box('2025 · release concentration',table('Market|Selection|Hours|Event hours|Share',H.event.filter(r=>r.universe==='original_complete').map(r=>[pair(r.instrument),r.group==='frozen_threshold'?'Frozen cutoff':'Top 10%',r.selected,r.event_windows,pct(r.estimate)]),'text'))+
 box('Five-market model archive',table('Market|Design|Hours|AUC|Brier score',H.roster.map(r=>[pair(r.instrument),esc(r.design),num(r.test_n),fmt(r.auc),fmt(r.brier,4)]),'text'));
 if(x){id('archiveSelect').value=archiveFilter;id('archiveSelect').onchange=e=>{archiveFilter=e.target.value;archive()}}
}
function ops(){
 const x=privateState;
 if(!x){id('ops').innerHTML=box('Private operations','<p>Live checks, machine paths, health notifications and local registers are only available on the collection computer. This snapshot has no live connection.</p><div class="links"><a href="#archive">Historical summaries</a><a href="#protocol">Proposed rules</a></div>');return}
 const lag=(Date.now()-Date.parse(x.time))/60000;
 id('ops').innerHTML=tiles([['Trial',esc(x.trial),'Clock authorization'],['Recorder',x.monitor?'Healthy':'Check','At the last health check'],['Session archives',num(x.sealedFiles),'Receipts only'],['Pending files',x.pending.length,'Sealed holdout']])+
 (lag>20?'<div class="callout">This local snapshot is over 20 minutes old. Check the scheduled journal task.</div>':'')+
 box('Commissioning status','<div class="stack"><div>Last recorder cycle<span>'+eat(x.lastCycle)+'</span></div><div>Minute timestamp<span>'+eat(x.lastBar)+'</span></div><div>Health check<span>'+eat(x.healthCheck)+'</span></div>'+Object.entries(x.feed).map(([s,v])=>'<div>'+pair(s)+badge(v)+'</div>').join('')+'</div>','Local metadata only. No trial probabilities or outcomes are read.')+
 box('Separate EUR/USD session holdout','<p>'+(x.pending.length?'Pending UTC archive dates · '+x.pending.map(esc).join(', '):'No outstanding files in the most recent source report.')+'</p><p class="muted">No sealed observations, quotes or performance measures are included. Existing source collection continues independently.</p>')+
 box('Health notification history','<a href="#alerts">Check recent notices, delivery and test records &#8594;</a>')+
 box('Recent local refreshes',table('Updated in EAT|Clock|Recorder|Pending files',x.healthHistory.slice().reverse().map(r=>[eat(r.time),esc(r.trial),r.monitor?'Healthy at check':'Check',r.pending.length])),'Up to 144 most recent local snapshots. The full activity log is in the research archive.');
}
function protocol(){
 const rows=['EURUSD','USDCAD','XAUUSD'].map(symbol=>{
  const at=weeks=>H.power.find(r=>r.instrument===symbol&&+r.weeks===weeks);
  const mid=at(24);
  return [pair(symbol),symbol==='XAUUSD'?'Descriptive':'Co-primary',...([12,24,52].map(w=>fmt(at(w).day_block_se,5))),num(mid.expected_pairs),mid.approx_80pct_delta?fmt(mid.approx_80pct_delta,4):'N/A'];
 });
 id('protocol').innerHTML='<div class="callout"><strong>Trial on hold.</strong> V2 remains unapproved. V3 is a draft for review. Approval of this exact document and separate readiness checks are required. This journal has no activation controls.</div>'+
 box('V3 \u00b7 EUR/USD and USD/CAD','<p>Both pairs were selected after reviewing 2025. XAU/USD is descriptive. The <a href="#tests">246 historical comparisons</a> disclose prior exploration. Their Holm values have no role in the prospective decision.</p>'+
 table('Proposed rule|Specification',[
 ['Primary sample','Complete six-hour windows with no covered release'],
 ['Paired difference','Model AUC minus the 2024 weekday-hour and release-timing AUC'],
 ['Uncertainty','10,000 paired trading-day draws per pair'],
 ['Alpha','5% two-sided family, 2.5% two-sided for each pair'],
 ['Joint decision','Both 1.25th percentile lower bounds must exceed zero'],
 ['Calibration per pair','Slope 0.8 to 1.2 and error at most 5 percentage points'],
 ['Uptime per pair','At least 95% of all scheduled hours'],
 ['Week 12','Health checks only, no performance review'],
 ['Week 24','Single binding decision, with no extension']],'text')+
 '<h3>Proposed v3 SHA-256</h3><code class="hash">'+esc(H.protocol)+'</code><div class="links"><a href="data/PROTOCOL_COPRIMARY_V3.md">Read the full draft</a><a href="data/proposal_manifest.json">Check file hashes</a><a href="data/PROTOCOL_USDCAD_V2.md">Unapproved v2 archive</a></div>')+
 box('Precision expected from the 2025 replay',table('Market|Role|12 wk SE|24 wk SE|52 wk SE|24 wk hours|80% gap at 24 wk',rows,'text')+
 '<p>The last column estimates the AUC gap needed for 80% power on one pair, before calibration and uptime checks. Joint success requires both pairs. Week 52 is a planning illustration only.</p><div class="links"><a href="data/POWER_NOTE.md">Power note</a><a href="data/power_2025.csv">Estimates and seeds</a></div>','SE is the projected standard error of the paired AUC difference. Each estimate uses 20,000 whole-date resamples.')+
 box('Which hours count?','<p>A release counts at the window start and up to, but excluding, the six-hour end. The benchmark uses the empirical rate for that weekday and hour, split by whether any of eleven covered releases is scheduled. Only the no-release group enters the primary analysis. The original three model flags stay unchanged.</p>'+
 '<p>The prospective calendar still needs verification and a version hash covering the full 24 weeks. Historical timetables cannot authorize a start.</p><div class="links"><a href="data/broad_calendar_2024.csv">2024 calendar</a><a href="data/broad_timing_2024.csv">2024 timing rates</a><a href="data/release_calendar.csv">2025 planning calendar</a></div>');
}
function localRefresh(){
 if(!local)return;
 const s=document.createElement('script');s.src='./private/local.js?at='+Date.now();s.onload=()=>{
  const next=window.FX_LOCAL;s.remove();
  if(!next||privateState?.time===next.time)return;
  privateState=next;id('connection').textContent='Private local view';id('fresh').textContent='Journal '+eat(privateState.time);id('refresh').hidden=false;
  overview();archive();ops();
 };s.onerror=()=>s.remove();document.head.append(s);
}
overview();resultPanel();comparisons();archive();ops();protocol();
window.addEventListener('hashchange',route);route();
if(['#alerts','#forecasts','#history','#study','#expiries'].includes(location.hash))window.addEventListener('load',()=>requestAnimationFrame(()=>window.scrollTo(0,0)),{once:true});
id('refresh').onclick=localRefresh;if(local){localRefresh();setInterval(localRefresh,60000);}
