'use strict';
/* The view renders private, read-only forecasts on the research computer.
   It never subscribes to the notification channel or issues a forecast. */
(()=>{
 const {board,valid,cutoff,pips}=window.FX_BOARD;
 const by=k=>document.getElementById(k);
 const solo=document.body.hasAttribute('data-report');
 const frozen=!!window.FX_PACKED;
 const localPage=!frozen&&((!document.body.hasAttribute('data-public')&&(location.protocol==='file:'||['localhost','127.0.0.1','[::1]'].includes(location.hostname))));
 const symbols=Object.keys(cutoff);
 const stamp=s=>Date.parse(s);
 const esc=v=>String(v??'').replace(/[&<>"']/g,x=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[x]));
 const pair=s=>s.slice(0,3)+'/'+s.slice(3);
 const pct=v=>Number.isFinite(v)?(100*v).toFixed(2)+'%':'—';
 const px=(s,n)=>Number.isFinite(n)?n.toFixed(s==='XAUUSD'?2:5):'—';
 const ds=(n,k=1)=>(n>0?'+':n<0?'−':'')+Math.abs(n).toFixed(k);
 const prior='https://investinglive.com/cms/media/images/FXO%20181226.jpg';
 const src=(url,label)=>'<a target="_blank" rel="noreferrer" href="'+esc(url)+'">'+esc(label)+'</a>';
 const dateText=(time,zone='EAT',type='clock')=>{
  if(time==null)return '—';
  const dt=new Date(time);
  if(!Number.isFinite(dt.getTime()))return '—';
  const opt={timeZone:zone==='UTC'?'UTC':'Africa/Nairobi',hourCycle:'h23'};
  if(type!=='date')Object.assign(opt,{hour:'2-digit',minute:'2-digit'});
  if(type==='second')opt.second='2-digit';
  if(type==='day'||type==='date'||type==='second')Object.assign(opt,{day:'2-digit',month:'short',year:'numeric'});
  return dt.toLocaleString('en-GB',opt).replace(',','');
 };
 const hours=(r,zone='EAT')=>dateText(r.start,zone)+'–'+dateText(r.end,zone)+(dateText(r.start,zone,'date')===dateText(r.end,zone,'date')?'':' (+1 day)');
 const small=t=>'<span class="under">'+esc(t)+'</span>';
 const state=(v,c='')=>'<span class="dTag '+c+'">'+esc(v)+'</span>';
 const styleKind=r=>r?.kind==='live'?state('Live issue','good'):r?.kind==='replay'?state('Replay','violet'):
  r?.kind==='reconstructed'?state('Recovered · '+r.source,'violet'):state('Missed','warn');
 const windowStamps=r=>'<b>'+dateText(r.start,'EAT','date')+'</b>'+small(hours(r)+' EAT · '+hours(r,'UTC')+' UTC');
 const table=(headers,rows,style='')=>'<div class="dScroller" tabindex="0"><table class="deskTable '+style+'"><thead><tr>'+headers.map(c=>'<th scope="col">'+esc(c)+'</th>').join('')+'</tr></thead><tbody>'+rows.map(r=>'<tr>'+r.map((c,i)=>'<td data-label="'+esc(headers[i])+'"><div>'+c+'</div></td>').join('')+'</tr>').join('')+'</tbody></table></div>';
 const blank=t=>'<div class="deskEmpty">'+esc(t)+'</div>';
 const chip=(v,p)=>'<a class="dButton" href="'+p+'">'+v+' &#8594;</a>';
 let data=null,recoveryRows=[],waiting=false,recoveryWaiting=false,fetchError=false,page=0,latestKey='';
 const clock=()=>frozen?stamp(data.time):Date.now();
 const active=r=>stamp(r.start)<=clock()&&clock()<stamp(r.end);
 function displayRows(){
  const recovered=new Map(recoveryRows.map(r=>[r.symbol+'@'+stamp(r.start),r]));
  return (data?.rows||[]).map(r=>{
   if(r.kind!=='missed')return r;
   const recovery=recovered.get(r.symbol+'@'+stamp(r.start));
   return recovery?{...r,...recovery,original_kind:'missed',missedReason:r.reason,kind:'reconstructed'}:r;
  });
 }
 function csv(name,headers,rows){
  const cell=v=>'"'+String(v??'').replaceAll('"','""')+'"';
  const a=document.createElement('a'),blob=new Blob([[headers,...rows].map(r=>r.map(cell).join(',')).join('\r\n')+'\r\n'],{type:'text/csv;charset=utf-8'});
  a.href=URL.createObjectURL(blob);a.download=name+'.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000);
 }
 function quality(){
  if(frozen)return ['Saved snapshot','violet'];
  if(!localPage)return ['Published view',''];
  if(fetchError)return ['Feed unavailable','warn'];
  if(!data)return ['Checking feed',''];
  const age=Date.now()-stamp(data.time);
  if(!(age>=-15000&&age<=180000))return ['Stale feed','warn'];
  if(data.state==='verified')return ['MT5 connected','good'];
  if(data.state==='outside schedule')return ['Outside session',''];
  return [data.state==='schedule expired'?'Schedule expired':'Check feed','warn'];
 }
 function currentBid(s){
  const q=data?.quotes?.[s];
  if(!q||quality()[1]!=='good'||clock()-stamp(q.asOf)>180000||clock()<stamp(q.asOf))return null;
  return q;
 }
 function latest(s){
  return displayRows().find(r=>r.symbol===s);
 }
 function badgeScore(r){
  return r.score>=r.cutoff?state('High activity','good'):state('Below cutoff');
 }
 function card(s,full){
  const r=latest(s),q=currentBid(s),ok=valid(r);
  const now=clock(),anchored=ok&&stamp(r.start)===Math.floor(now/3600000)*3600000;
  const label=!r?'No record':r.kind==='reconstructed'?'Reconstructed · '+r.source:r.kind==='missed'?'Missed':!active(r)?'Ended':!anchored?'Earlier window':r.kind==='replay'?'Reconstructed':'Live issue';
  const tone=label==='Live issue'?'good':label.startsWith('Reconstructed')?'violet':label==='Missed'?'warn':'';
  const price=q?'Bid '+px(s,q.bid)+' · '+dateText(q.asOf)+' EAT':'No fresh bid';
  const recent=data?.rows.find(v=>v.symbol===s&&v.kind==='live'&&valid(v));
  const missing=r?.kind==='missed'?'<div class="dWindow">'+dateText(r.start,'EAT','day')+' EAT · No issue</div>'+(recent?'<div class="dSmallQuote">Last live forecast <b>'+pct(recent.score)+'</b>'+small(dateText(recent.start,'EAT','day')+' EAT · '+hours(recent)+' EAT')+'</div>':''):'';
  const lead='<div class="dFlex"><strong>'+pair(s)+'</strong>'+state(label,tone)+'</div>';
  const next=data?.next?.[s],nextKnown=next&&stamp(next)>now;
  const detail=ok?'<div class="dReading"><span>'+pct(r.score)+'</span>'+badgeScore(r)+'</div>'+
    '<div class="dScale" role="img" aria-label="Forecast '+pct(r.score)+', high activity at '+pct(r.cutoff)+'"><i style="width:'+100*r.score+'%"></i><b style="left:'+100*r.cutoff+'%"></b></div>'+
    '<div class="dFlex readingNote"><span>Cutoff '+pct(r.cutoff)+'</span><span>Hour rate '+pct(r.benchmark)+'</span></div>'+
    '<div class="dWindow">'+dateText(r.start,'EAT','date')+' · '+hours(r)+' EAT</div>'+
    (full?'<div class="dWindowSub">'+hours(r,'UTC')+' UTC · '+(r.kind==='live'?'Issued ':r.kind==='reconstructed'?'Reconstructed from '+esc(r.source)+' · ':'Replayed ')+dateText(r.computed,'EAT','second')+' EAT'+(r.kind==='reconstructed'?' · original issue missed':'')+'</div>'+
     '<dl class="dSmallList"><div><dt>Starting bid</dt><dd>'+px(s,r.bid)+'</dd></div><div><dt>Expansion size</dt><dd>'+(s==='XAUUSD'?'$'+r.move.toFixed(2):(10000*r.move).toFixed(1)+' pips')+'</dd></div>'+
     '<div><dt>Lower price</dt><dd>'+px(s,r.bid-r.move)+'</dd></div><div><dt>Upper price</dt><dd>'+px(s,r.bid+r.move)+'</dd></div></dl>':'')
    :(missing||blank('No valid hourly forecast available.'));
  return '<div class="dQuote">'+lead+detail+'<div class="dSmallQuote">'+price+'</div>'+(full&&nextKnown?'<div class="dWindowSub">Next scheduled start · '+dateText(next,'EAT','day')+' EAT</div>':'')+'</div>';
 }
 function summaryLink(){
  const rows=displayRows(),counts=rows.reduce((m,x)=>{m[x.kind]=(m[x.kind]||0)+1;return m},{});
  return '<div class="dBoardLink"><div><b>MT5 register</b> '+(data?' · '+(counts.live||0)+' issued · '+(counts.reconstructed||0)+' recovered · '+(counts.missed||0)+' missed · '+(counts.replay||0)+' replayed':' · Research PC only')+'</div><div class="dInline"><a href="#history" data-all-high>Crossings</a><a href="#history" data-all-predictions>All predictions &#8594;</a></div></div>';
 }
 function dashboard(){
  const [label,tone]=quality(),lastLabel=data?'Feed checked '+dateText(data.time,'EAT','second')+' EAT':'Private read-only display';
  const fresh=data?.rows.filter(r=>valid(r)&&r.kind==='live')||[];
  const subtitle=data&&tone==='warn'?'Quote feed unavailable or stale. The last saved forecasts remain visible. Run UPDATE.cmd and keep the verified demo investor session open.':!data?localPage?(fetchError?'No verified forecast file is available.':'Waiting for the private MT5 feed.'):'Live forecasts are private to the research computer.':fresh.length?
   'The newest scheduled forecast for each instrument is shown, including scores below the cutoff.':
   'Earlier hours were reconstructed. '+(clock()<stamp(data.firstLive)?'First scheduled live issue '+dateText(data.firstLive,'EAT','day')+' EAT.':'No verified live issue yet.');
  for(const [key,full] of [['nowOverview',false],['nowAlerts',false],['liveTop',true]]){
   const el=by(key);if(!el)continue;
   el.innerHTML='<div class="dStrip"><div class="dFlex"><div><h2>Six-hour expansion forecasts</h2><div class="dMeta">'+esc(lastLabel)+'</div></div>'+
    '<div class="dInline">'+state(label,tone)+(full?'':chip('Forecast log','#forecasts'))+'</div></div>'+
    (data?'<div class="dGrid">'+symbols.map(s=>card(s,full)).join('')+'</div>':'')+
    '<div class="dFootnote">'+esc(subtitle)+'</div>'+
    summaryLink()+'</div>';
  }
 }
 function initForecast(){
  if(!by('forecasts'))return;
  by('forecasts').innerHTML='<div id="liveTop"></div><section class="box"><div class="dFlex"><h2>Hourly forecast log</h2><button id="downloadIssues">Save filtered CSV</button></div>'+
    '<div class="deskControls"><label>Market<select id="deskMarket"><option value="all">All markets</option>'+symbols.map(s=>'<option value="'+s+'">'+pair(s)+'</option>').join('')+'</select></label>'+
    '<label>Source<select id="deskOrigin"><option value="any">All sources</option><option value="live">Live issues only</option><option value="reconstructed">Recovered/reconstructed</option><option value="replay">Earlier replay only</option><option value="missed">Unrecovered missed</option></select></label>'+
    '<label>Activity<select id="deskActivity"><option value="all">All probabilities</option><option value="high">At or above cutoff</option></select></label>'+
    '<label>Rows<select id="deskLimit"><option>10</option><option>5</option><option>24</option><option>50</option></select></label></div>'+
    '<div id="deskSummary" class="dMeta"></div><div id="deskHistory"></div><div class="dFlex dNav" id="deskNav"></div></section>'+
    '<section class="box"><h2>How the live display works</h2><p>At each eligible hour, the frozen 2024 model uses completed bid minutes and the original payrolls, CPI and FOMC calendar. A forecast estimates the chance of a move in either direction of at least 1.5 times the six-hour volatility estimate. The two prices mark that move size. Neither price is a target.</p>'+
    '<p>New live issues must arrive within 120 seconds. The original missed record is preserved. After recovery, the journal can reconstruct its score from MT5 history, using Dukascopy only when MT5 history is unavailable. Reconstructed rows name their source and never become live issues or trial observations. The latest completed bid refreshes separately each minute. The marker on each bar is the instrument’s frozen cutoff.</p>'+
    '<p>The display is independent of the held trial. There are no orders, outcome tests or model notifications. The log retains every scheduled issue since the display started. The <a href="#history">full history</a> also includes the 90-day retrospective, training and earlier replays. Use its Past 90 days filter to browse by start date. <a href="#alerts">Browse older replays and health notices</a>.</p></section>';
  for(const k of ['deskMarket','deskOrigin','deskActivity','deskLimit'])by(k).onchange=()=>{page=0;historyView()};
 }
 function historyView(){
  if(!by('deskHistory'))return;
  const s=by('deskMarket').value,origin=by('deskOrigin').value,high=by('deskActivity').value==='high',size=+by('deskLimit').value;
  const items=displayRows().filter(r=>(s==='all'||r.symbol===s)&&(origin==='any'||r.kind===origin)&&(!high||(valid(r)&&r.score>=r.cutoff)));
  page=Math.max(0,Math.min(page,Math.ceil(items.length/size)-1));
  const subset=items.slice(page*size,(page+1)*size);
  by('deskSummary').textContent=items.length+' entries · '+items.filter(r=>r.kind==='live').length+' on-time · '+items.filter(r=>r.kind==='reconstructed').length+' recovered · '+items.filter(r=>r.kind==='replay').length+' earlier replay · '+items.filter(r=>r.kind==='missed').length+' unrecovered missed';
  by('deskHistory').innerHTML=items.length?table(['Instrument','Window start → end','Recorded EAT','Probability','Cutoff','Gap','Hour rate','Status'],subset.map(r=>{
   const ok=valid(r);
   return [pair(r.symbol)+'<br>'+styleKind(r),windowStamps(r),dateText(r.computed,'EAT','second'),ok?'<b>'+pct(r.score)+'</b>':'—',pct(r.cutoff),ok?ds(100*(r.score-r.cutoff),2)+' pp':'—',pct(r.benchmark),ok?badgeScore(r):'No issue'];
  })):blank('No records for this selection.');
  by('deskNav').innerHTML='<span>'+(items.length?page*size+1+'–'+(page*size+subset.length)+' of '+items.length:'')+'</span><div class="dInline"><button id="moreNew" '+(!page?'disabled':'')+'>Newer</button><button id="moreOld" '+((page+1)*size>=items.length?'disabled':'')+'>Older</button></div>';
  by('moreNew').onclick=()=>{page--;historyView()};by('moreOld').onclick=()=>{page++;historyView()};
  by('downloadIssues').disabled=!items.length;
  by('downloadIssues').onclick=()=>csv('journal-hourly-'+s+'-'+origin,['scope','symbol','kind','original_issue_status','source_feed','start_utc','end_utc','start_eat','end_eat','computed_utc','probability','cutoff','high','bid_at_start','expansion_size','hour_reference','model_hash'],
    items.map(r=>['Independent research only',r.symbol,r.kind,r.kind==='reconstructed'?'missed':'',r.source||'MT5',r.start,r.end,dateText(r.start,'EAT','day'),dateText(r.end,'EAT','day'),r.computed,r.score,r.cutoff,valid(r)?r.score>=r.cutoff:'',r.bid,r.move,r.benchmark,data.model]));
 }
 function initReport(){
  const root=by('expiries');if(!root)return;
  const recap=table(['Market','Board spot','Strike','Notional','Pips from spot','Forecast coverage'],board.levels.map(([s,k,a])=>{
   const hot=s==='EURGBP'&&k==='0.8375',tracked=Object.hasOwn(cutoff,s);
   return ['<strong>'+pair(s)+'</strong>',board.spot[s],'<b class="'+(hot?'strong':'')+'">'+k+'</b>',a.endsWith('bn')?'<b>'+a+'</b>':a,ds(pips(s,+k-(+board.spot[s])),0),
    tracked?state('Model available','good'):hot?state('Source highlight','violet')+' '+small('No model'):'No model'];
  }),'dBoard');
  root.innerHTML='<section class="dHero"><div><small>MONDAY &nbsp; / &nbsp; 21 DECEMBER 2026</small><h2>New York option cut</h2><p>8 listed strikes · 3 pairs · 1 pair covered by the model</p></div>'+
    '<div class="dCut"><b>18:00 EAT</b><span>10:00 New York · 15:00 UTC</span><span id="cutState"></span></div></section>'+
    '<div class="dFlex dReportLine"><div>'+src(board.article,'InvestingLive · Justin Low')+' published 08:59:46 EAT · Journal report 15:54 EAT</div>'+
    '<div class="dInline">'+(solo?(frozen?'':chip('Journal','index.html#expiries')):chip('Standalone HTML','expiry-2026-12-21.html'))+'<button id="printBoard">Print / PDF</button></div></div>'+
    '<div class="callout"><b>Archived board</b> · This page records published expiries. No level has been approved as a forecast. '+(solo?'':'<a href="#study">Read the separate strike study</a>')+'</div>'+
    '<section class="box"><div class="dFlex"><h2>All published levels</h2><div class="dInline">'+src(board.image,'Original board')+'<button id="saveBoard">Levels CSV</button></div></div>'+
    '<p><strong>EUR/GBP 0.8375</strong> was the nearest expiry worth at least a billion in its printed currency. At €1.2bn, it stood 14 pips above the board’s 0.8361. InvestingLive highlighted possible hedging resistance there ahead of the holiday. Thin liquidity can also amplify a surprise.</p>'+
    recap+'<p class="dMeta">Distances use InvestingLive’s spot snapshot. A positive sign means above that spot. Blank listings for GBP/USD (1.2774), USD/CHF (0.8672), USD/CAD (1.4405), AUD/USD (0.6472) and NZD/USD (0.5358) leave the amount unknown. Gold is outside this FX board.</p>'+
    '<p><b>USD/JPY</b> had the largest printed amount at 162.50, 66 pips above spot. The nearer 162.00 was 16 pips away. The $2.3bn at 160.00–160.15 was at least 169 pips below spot. The amounts alone do not tell us how dealers will hedge.</p></section>'+
    '<section class="box"><h2>What changed since Friday</h2><p>'+src(prior,'Friday’s board')+' had €1.1bn expiring at EUR/GBP 0.8375, then nine pips below spot. Its Monday preview showed €1.0bn there. Monday’s final amount was €200m higher. USD/JPY 162.50 was absent from that preview.</p>'+
    '<p>In the six dated reports available over the previous 30 days, EUR/GBP 0.8375 appeared twice and USD/JPY 160.00 three times. The '+src('https://investinglive.com/orders/fx-option-expiries-for-14-december-10am-new-york-cut/','14 December article')+' still leaves the earlier preview of EUR/USD 1.1000 unconfirmed.</p>'+
    '<details><summary>Independent amount check and sources</summary><p>'+src('https://tradersweek.com/forex/option-expiries','TradersWeek')+' showed at least €579.5m at EUR/USD 1.0775. At EUR/GBP it separated €440.9m at 0.8375 from €749.7m at 0.8374. At USD/JPY 162.50 it showed $495.9m. These differences remain unresolved. The table retains InvestingLive’s figures.</p>'+
    '<p>Published 21 December 2026 at 05:59:46 UTC. The board uses Monday’s column only. '+src('https://chatgpt.com/space/page_b90a7dba368081919815cd8f29b183a5','FX Option Expiry Tracker')+' · '+src(board.article,'Source article')+' · '+src(board.image,'Source image')+'</p></details></section>'+
    '<div class="dMeta">Research archive · No model-linked strike recommendations.</div>';
  by('printBoard').onclick=()=>window.print();
  by('saveBoard').onclick=()=>csv('fx-expiries-'+board.date,['date','source_published_utc','cut_utc','symbol','board_spot','strike','amount','distance_pips','source'],board.levels.map(([s,k,a])=>[board.date,board.published,board.cut,s,board.spot[s],k,a,Math.round(pips(s,+k-Number(board.spot[s]))),board.image]));
 }
 function refreshPanel(){
  if(by('cutState'))by('cutState').textContent=clock()>=stamp(board.cut)?'Expired':'Before cut';
 }
 function accept(v){
  const model='473d7fa940ad1ed90c79aad520502752d775406eba695863d3897ed695703087';
  if(v?.schema!==1||v.scope!=='research-display'||v.model!==model||!Number.isFinite(stamp(v.time))||!Array.isArray(v.rows)||!Array.isArray(v.reference))return false;
  const seen=new Set();
  for(const r of [...v.rows,...v.reference]){
   if(!symbols.includes(r.symbol)||!(r.kind==='missed'||valid(r))||!Number.isFinite(stamp(r.start))||stamp(r.start)>stamp(v.time))return false;
   if(r.kind!=='missed'&&(!Number.isFinite(r.benchmark)||r.high!==(r.score>=r.cutoff)))return false;
   if(r.kind==='live'&&(stamp(r.start)<stamp(v.firstLive)||stamp(r.computed)>stamp(v.time)))return false;
   const k=r.symbol+'@'+stamp(r.start);
   if(seen.has(k))return false;seen.add(k);
  }
  if(data&&stamp(data.time)>stamp(v.time))return false;
  data=v;return true;
 }
 function recoveries(v){
  if(v?.schema!==1||v.scope!=='Display-only reconstruction. Never an on-time issue or trial observation.'||
     v.model!=='473d7fa940ad1ed90c79aad520502752d775406eba695863d3897ed695703087'||
     !Number.isFinite(stamp(v.exported))||!Array.isArray(v.rows))return false;
  const missed=new Set((data?.rows||[]).filter(r=>r.kind==='missed').map(r=>r.symbol+'@'+stamp(r.start)));
  const seen=new Set();
  for(const r of v.rows){
   if(!valid(r)||r.kind!=='reconstructed'||r.original_kind!=='missed'||
      !['MT5','Dukascopy'].includes(r.source)||!missed.has(r.symbol+'@'+stamp(r.start))||
      !Number.isFinite(r.benchmark)||r.high!==(r.score>=r.cutoff))return false;
   const key=r.symbol+'@'+stamp(r.start);
   if(seen.has(key))return false;
   seen.add(key);
  }
  recoveryRows=v.rows;
  return true;
 }
 function updateRecoveries(){
  if(!localPage||recoveryWaiting)return;
  recoveryWaiting=true;
  const el=document.createElement('script');el.src='./private/recovered_forecasts.js?at='+Date.now();
  window.FX_RECOVERED_FORECASTS=null;
  el.onload=el.onerror=()=>{
   const ok=recoveries(window.FX_RECOVERED_FORECASTS);
   window.FX_RECOVERED_FORECASTS=null;el.remove();recoveryWaiting=false;
   if(!ok)recoveryRows=[];
   render(true);
  };
  document.head.append(el);
 }
 function render(force=false){
  const key=[data?.rows.length,data?.rows[0]?.start,data?.rows[0]?.computed,recoveryRows.length,recoveryRows[0]?.computed,!!data].join('|');
  if(force||latestKey!==key){historyView();latestKey=key}
  dashboard();refreshPanel(force);
  if(!solo)window.dispatchEvent(new CustomEvent('fxissues',{detail:data?{...data,rows:displayRows()}:data}));
 }
 function update(){
  if(!localPage||waiting)return;
  waiting=true;
  const el=document.createElement('script');
  el.src='./private/forecast_view.js?at='+Date.now();
  window.FX_FORECAST_VIEW=null;
  el.onload=el.onerror=()=>{
   try{fetchError=!accept(window.FX_FORECAST_VIEW)}catch(_){fetchError=true}
   window.FX_FORECAST_VIEW=null;
   el.remove();waiting=false;render();updateRecoveries();
  };
  document.head.append(el);
 }
 if(!solo)window.FX_GET_ISSUES=()=>data;
 initForecast();initReport();
 if(frozen&&!accept(window.FX_PACKED))throw new Error('Invalid saved research snapshot');
 render(true);
 if(localPage&&!solo){
  update();
  setInterval(()=>{if(!document.hidden)update()},15000);
  by('refresh')?.addEventListener('click',update);
  document.addEventListener('visibilitychange',()=>{if(!document.hidden)update()});
  window.addEventListener('pageshow',update);
 }
 if(!solo){
  window.addEventListener('journaloverview',dashboard);
  window.addEventListener('hashchange',()=>{update();render()});
 }
})();
