'use strict';
/* The view renders private, read-only forecasts on the research computer.
   It never subscribes to the notification channel or issues a forecast. */
(()=>{
 const api=window.FX_BOARD,{board,archive,valid,cutoff,windows,pips}=api;
 const by=k=>document.getElementById(k);
 const solo=document.body.hasAttribute('data-report');
 const frozen=!!window.FX_PACKED;
 const localPage=!frozen&&(location.protocol==='file:'||['localhost','127.0.0.1','[::1]'].includes(location.hostname));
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
 const styleKind=r=>r?.kind==='live'?state('Live issue','good'):r?.kind==='replay'?state('Replay','violet'):state('Missed','warn');
 const windowStamps=r=>'<b>'+dateText(r.start,'EAT','date')+'</b>'+small(hours(r)+' EAT · '+hours(r,'UTC')+' UTC');
 const table=(headers,rows,style='')=>'<div class="dScroller" tabindex="0"><table class="deskTable '+style+'"><thead><tr>'+headers.map(c=>'<th scope="col">'+esc(c)+'</th>').join('')+'</tr></thead><tbody>'+rows.map(r=>'<tr>'+r.map((c,i)=>'<td data-label="'+esc(headers[i])+'"><div>'+c+'</div></td>').join('')+'</tr>').join('')+'</tbody></table></div>';
 const blank=t=>'<div class="deskEmpty">'+esc(t)+'</div>';
 const chip=(v,p)=>'<a class="dButton" href="'+p+'">'+v+' &#8594;</a>';
 let data=null,waiting=false,fetchError=false,selected={},page=0,latestKey='',drawn='';
 const clock=()=>frozen?stamp(data.time):Date.now();
 const active=r=>stamp(r.start)<=clock()&&clock()<stamp(r.end);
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
  return data?.rows.find(r=>r.symbol===s);
 }
 function badgeScore(r){
  return r.score>=r.cutoff?state('High activity','good'):state('Below cutoff');
 }
 function card(s,full){
  const r=latest(s),q=currentBid(s),ok=valid(r);
  const now=clock(),anchored=ok&&stamp(r.start)===Math.floor(now/3600000)*3600000;
  const label=!r?'No record':r.kind==='missed'?'Missed':!active(r)?'Ended':!anchored?'Earlier window':r.kind==='replay'?'Reconstructed':'Live issue';
  const tone=label==='Live issue'?'good':label==='Reconstructed'?'violet':label==='Missed'?'warn':'';
  const price=q?'Bid '+px(s,q.bid)+' · '+dateText(q.asOf)+' EAT':'No fresh bid';
  const lead='<div class="dFlex"><strong>'+pair(s)+'</strong>'+state(label,tone)+'</div>';
  const next=data?.next?.[s],nextKnown=next&&stamp(next)>now;
  const detail=ok?'<div class="dReading"><span>'+pct(r.score)+'</span>'+badgeScore(r)+'</div>'+
    '<div class="dScale" role="img" aria-label="Forecast '+pct(r.score)+', high activity at '+pct(r.cutoff)+'"><i style="width:'+100*r.score+'%"></i><b style="left:'+100*r.cutoff+'%"></b></div>'+
    '<div class="dFlex readingNote"><span>Cutoff '+pct(r.cutoff)+'</span><span>Hour rate '+pct(r.benchmark)+'</span></div>'+
    '<div class="dWindow">'+dateText(r.start,'EAT','date')+' · '+hours(r)+' EAT</div>'+
    (full?'<div class="dWindowSub">'+hours(r,'UTC')+' UTC · '+(r.kind==='live'?'Issued ':'Replayed ')+dateText(r.computed,'EAT','second')+' EAT</div>'+
     '<dl class="dSmallList"><div><dt>Starting bid</dt><dd>'+px(s,r.bid)+'</dd></div><div><dt>Expansion size</dt><dd>'+(s==='XAUUSD'?'$'+r.move.toFixed(2):(10000*r.move).toFixed(1)+' pips')+'</dd></div>'+
     '<div><dt>Lower price</dt><dd>'+px(s,r.bid-r.move)+'</dd></div><div><dt>Upper price</dt><dd>'+px(s,r.bid+r.move)+'</dd></div></dl>':'')
    :blank(r?.kind==='missed'?'No verified issue before the deadline.':'No valid hourly forecast available.');
  return '<div class="dQuote">'+lead+detail+'<div class="dSmallQuote">'+price+'</div>'+(full&&nextKnown?'<div class="dWindowSub">Next scheduled start · '+dateText(next,'EAT','day')+' EAT</div>':'')+'</div>';
 }
 function summaryLink(){
  const slots=windows(board,data?.rows||[]),hit=slots.filter(x=>x.high),all=slots.filter(x=>x.eligible).length;
  const status=clock()>=stamp(board.cut)?'Expired 18:00 EAT':'Cut 18:00 EAT';
  const line=!all?'':hit.length?'EUR/USD 1.0775 · '+hit.length+' of '+all+' windows qualified':
   'EUR/USD 1.0775 · 0 of '+all+' windows qualified';
  return '<div class="dBoardLink"><div><b>21 December 2026</b> · '+status+(line?'<div>'+line+'</div>':'')+'</div><a href="#expiries">Check expiry levels &#8594;</a></div>';
 }
 function dashboard(){
  const [label,tone]=quality(),lastLabel=data?'Quotes checked '+dateText(data.time,'EAT','second')+' EAT':'Private read-only display';
  const fresh=data?.rows.filter(r=>valid(r)&&r.kind==='live')||[];
  const subtitle=!data?localPage?(fetchError?'No verified forecast file is available.':'Waiting for the private MT5 feed.'):'Live forecasts are private to the research computer.':fresh.length?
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
    '<label>Source<select id="deskOrigin"><option value="any">Live and replay</option><option value="live">Live issues only</option><option value="replay">Reconstructed only</option><option value="missed">Missed hours</option></select></label>'+
    '<label>Activity<select id="deskActivity"><option value="all">All probabilities</option><option value="high">At or above cutoff</option></select></label>'+
    '<label>Rows<select id="deskLimit"><option>10</option><option>5</option><option>24</option><option>50</option></select></label></div>'+
    '<div id="deskSummary" class="dMeta"></div><div id="deskHistory"></div><div class="dFlex dNav" id="deskNav"></div></section>'+
    '<section class="box"><h2>How the live display works</h2><p>At each eligible hour, the frozen 2024 model uses completed bid minutes and the original payrolls, CPI and FOMC calendar. A forecast estimates the chance of a move in either direction of at least 1.5 times the six-hour volatility estimate. The two prices mark that move size. Neither price is a target.</p>'+
    '<p>New live issues must arrive within 120 seconds. Late or unavailable starts stay missed. Earlier 21 December hours were reconstructed from historical MT5 bars and never become live issues. The latest completed bid refreshes separately each minute. The marker on each bar is the instrument’s frozen cutoff.</p>'+
    '<p>The display is independent of the held trial. There are no orders, outcome tests or model notifications. The log shows 31 days of recent issues plus the dated 21 December review. <a href="#alerts">Browse older replays and health notices</a>.</p></section>';
  for(const k of ['deskMarket','deskOrigin','deskActivity','deskLimit'])by(k).onchange=()=>{page=0;historyView()};
 }
 function historyView(){
  if(!by('deskHistory'))return;
  const s=by('deskMarket').value,origin=by('deskOrigin').value,high=by('deskActivity').value==='high',size=+by('deskLimit').value;
  const items=(data?.rows||[]).filter(r=>(s==='all'||r.symbol===s)&&(origin==='any'||r.kind===origin)&&(!high||(valid(r)&&r.score>=r.cutoff)));
  page=Math.max(0,Math.min(page,Math.ceil(items.length/size)-1));
  const subset=items.slice(page*size,(page+1)*size);
  by('deskSummary').textContent=items.length+' entries · '+items.filter(r=>r.kind==='live').length+' live · '+items.filter(r=>r.kind==='replay').length+' reconstructed · '+items.filter(r=>r.kind==='missed').length+' missed';
  by('deskHistory').innerHTML=items.length?table(['Instrument','Window start → end','Recorded EAT','Probability','Cutoff','Gap','Hour rate','Expiry at cut'],subset.map(r=>{
   const ok=valid(r),related=api.canUse(board,r);
   const m=related?(api.matched(board,r)?'Matched':'Below cutoff'):'—';
   return [pair(r.symbol)+'<br>'+styleKind(r),windowStamps(r),dateText(r.computed,'EAT','second'),ok?'<b>'+pct(r.score)+'</b>':'—',pct(r.cutoff),ok?ds(100*(r.score-r.cutoff),2)+' pp':'—',pct(r.benchmark),related?'<a data-hour="'+stamp(r.start)+'" href="#expiries">'+m+'</a>':m];
  })):blank('No records for this selection.');
  by('deskHistory').querySelectorAll('a[data-hour]').forEach(a=>a.onclick=()=>{selected.boardMatch=Number(a.dataset.hour);drawSlots(board)});
  by('deskNav').innerHTML='<span>'+(items.length?page*size+1+'–'+(page*size+subset.length)+' of '+items.length:'')+'</span><div class="dInline"><button id="moreNew" '+(!page?'disabled':'')+'>Newer</button><button id="moreOld" '+((page+1)*size>=items.length?'disabled':'')+'>Older</button></div>';
  by('moreNew').onclick=()=>{page--;historyView()};by('moreOld').onclick=()=>{page++;historyView()};
  by('downloadIssues').disabled=!items.length;
  by('downloadIssues').onclick=()=>csv('journal-hourly-'+s+'-'+origin,['scope','symbol','kind','start_utc','end_utc','start_eat','end_eat','computed_utc','probability','cutoff','high','bid_at_start','expansion_size','hour_reference','model_hash'],
    items.map(r=>['Independent research only',r.symbol,r.kind,r.start,r.end,dateText(r.start,'EAT','day'),dateText(r.end,'EAT','day'),r.computed,r.score,r.cutoff,valid(r)?r.score>=r.cutoff:'',r.bid,r.move,r.benchmark,data.model]));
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
    '<section class="box"><div class="dFlex"><div><small>EUR/USD &nbsp; / &nbsp; 21 DEC</small><h2>1.0775 · €580m</h2></div><div class="dInline"><span id="boardFeed"></span><button id="saveToday">Window CSV</button></div></div>'+
    '<div id="boardMatch"></div><div class="dFootnote" id="boardFoot"></div></section>'+
    '<section class="box"><div class="dFlex"><h2>All published levels</h2><div class="dInline">'+src(board.image,'Original board')+'<button id="saveBoard">Levels CSV</button></div></div>'+
    '<p><strong>EUR/GBP 0.8375</strong> was the nearest expiry worth at least a billion in its printed currency. At €1.2bn, it stood 14 pips above the board’s 0.8361. InvestingLive highlighted possible hedging resistance there ahead of the holiday. Thin liquidity can also amplify a surprise.</p>'+
    recap+'<p class="dMeta">Distances use InvestingLive’s spot snapshot. A positive sign means above that spot. Blank listings for GBP/USD (1.2774), USD/CHF (0.8672), USD/CAD (1.4405), AUD/USD (0.6472) and NZD/USD (0.5358) leave the amount unknown. Gold is outside this FX board.</p>'+
    '<p><b>USD/JPY</b> had the largest printed amount at 162.50, 66 pips above spot. The nearer 162.00 was 16 pips away. The $2.3bn at 160.00–160.15 was at least 169 pips below spot. The amounts alone do not tell us how dealers will hedge.</p></section>'+
    '<section class="box"><h2>What changed since Friday</h2><p>'+src(prior,'Friday’s board')+' had €1.1bn expiring at EUR/GBP 0.8375, then nine pips below spot. Its Monday preview showed €1.0bn there. Monday’s final amount was €200m higher. USD/JPY 162.50 was absent from that preview.</p>'+
    '<p>In the six dated reports available over the previous 30 days, EUR/GBP 0.8375 appeared twice and USD/JPY 160.00 three times. The '+src('https://investinglive.com/orders/fx-option-expiries-for-14-december-10am-new-york-cut/','14 December article')+' still leaves the earlier preview of EUR/USD 1.1000 unconfirmed.</p>'+
    '<details><summary>Independent amount check and sources</summary><p>'+src('https://tradersweek.com/forex/option-expiries','TradersWeek')+' showed at least €579.5m at EUR/USD 1.0775. At EUR/GBP it separated €440.9m at 0.8375 from €749.7m at 0.8374. At USD/JPY 162.50 it showed $495.9m. These differences remain unresolved. The table retains InvestingLive’s figures.</p>'+
    '<p>Published 21 December 2026 at 05:59:46 UTC. The board uses Monday’s column only. '+src('https://chatgpt.com/space/page_b90a7dba368081919815cd8f29b183a5','FX Option Expiry Tracker')+' · '+src(board.article,'Source article')+' · '+src(board.image,'Source image')+'</p></details></section>'+
    '<section class="box" id="olderCut"><div class="dFlex"><div><small>EXPIRED &nbsp; / &nbsp; HISTORICAL REPLAY</small><h2>10 December · EUR/USD</h2></div><button id="savePrior">Window CSV</button></div>'+
    '<p>The earlier '+src(archive.article,'10 December article')+' was published at 09:23:46 EAT. Its '+src(archive.image,'11 EUR/USD strikes')+' expired at 18:00 EAT that day. US CPI at 16:30 EAT was inside each of the four high-activity windows.</p><div id="priorMatch"></div></section>'+
    '<section class="box dMethod"><h2>How levels qualify</h2><p>First, the board must have been published by the hourly start. The listed pair must have its own forecast, and the cut must fall strictly between that start and the six-hour end. That gives five possible starts, 13:00 to 17:00 EAT. A start at noon ends exactly at the cut and is excluded.</p>'+
    '<p>A window qualifies when its probability meets the full-precision cutoff frozen from 2024. EUR/USD uses '+pct(cutoff.EURUSD)+' when rounded for display. A second label compares the strike’s distance from the last completed MT5 bid at the start with 1.5 times estimated six-hour volatility. This describes distance only.</p>'+
    '<p>The model estimates expansion in either direction over the whole window. It cannot say which strike will trade, when the move will occur or whether price will reverse. The post-cut portion of each window carries no active expiry. These overlapping hours are exploratory. No trade, notification or trial result follows from a match.</p>'+
    '<div id="forecastProvenance" class="dMeta"></div></section>';
  by('printBoard').onclick=()=>window.print();
  by('saveBoard').onclick=()=>csv('fx-expiries-'+board.date,['date','source_published_utc','cut_utc','symbol','board_spot','strike','amount','distance_pips','source'],board.levels.map(([s,k,a])=>[board.date,board.published,board.cut,s,board.spot[s],k,a,Math.round(pips(s,+k-Number(board.spot[s]))),board.image]));
 }
 function slotStatus(o){
  if(o.eligible)return o.high?'Qualified':'Below cutoff';
  if(o.r?.kind==='missed')return 'Missed';
  if(o.r)return 'Unverified';
  if(!data)return 'Unavailable';
  return clock()<o.start?'Pending':clock()<o.start+120000?'Awaiting issue':'No record';
 }
 function audit(b,slots){
  const levels=b.levels.filter(l=>l[0]==='EURUSD');
  const rows=slots.flatMap(o=>levels.map(([s,k,a])=>{
   const r=o.eligible?o.r:null;
   return [b.date,b.published,b.cut,s,k,a,new Date(o.start).toISOString(),new Date(o.end).toISOString(),
     dateText(o.start,'EAT','day'),dateText(o.end,'EAT','day'),o.r?.kind,r?.computed,slotStatus(o),r?.score,cutoff[s],
     r?.benchmark,r?.bid,r?pips(s,+k-r.bid).toFixed(1):'',r?pips(s,r.move).toFixed(1):'',r?Math.abs(+k-r.bid)<=r.move+1e-12:'',
     r?o.high:'',r?.lastBar,data?.model,b.image];
  }));
  csv('expiry-window-review-'+b.date,['date','published_utc','cut_utc','symbol','strike','notional','start_utc','end_utc','start_eat','end_eat','source_type','computed_utc','status','probability','cutoff','hour_reference','start_bid','distance_pips','expansion_pips','within_one_expansion','matched','last_input_utc','model_sha256','source_image'],rows);
 }
 function drawSlots(b){
  const earlier=b===archive,id=earlier?'priorMatch':'boardMatch',host=by(id);
  if(!host)return;
  const z=windows(b,(earlier?data?.reference:data?.rows)||[]);
  const good=z.filter(x=>x.eligible),hits=good.filter(x=>x.high),pending=z.filter(x=>!x.r&&clock()<x.start+120000).length;
  const best=good.slice().sort((a,c)=>c.r.score-a.r.score)[0];
  const button=by(earlier?'savePrior':'saveToday');
  button.disabled=!data;button.onclick=()=>audit(b,z);
  if(!data){
   host.innerHTML=blank(localPage?(fetchError?'The private forecast feed is unavailable. Matches cannot be assessed.':'Reading the local forecast feed…'):'Forecasts and matches are private to the research computer. The source board is available below.');
   return;
  }
  const choice=z.find(x=>x.start===selected[id])||(earlier?best:hits.at(-1))||good.at(-1)||z[0];
  const summary=good.length?(hits.length?hits.length+' of '+good.length+' windows qualified':'No qualifying level in '+good.length+' scored window'+(good.length===1?'':'s')):'No verified forecast available';
  const count=hits.length?hits[0].matches.length:0;
  const note=(best?'Highest forecast '+pct(best.r.score)+' at '+dateText(best.start)+' EAT · Cutoff '+pct(cutoff.EURUSD)+'. ':'')+
    (pending?pending+' pending. ':'')+(z.length-good.length-pending>0?(z.length-good.length-pending)+' unavailable. ':'')+
    (hits.length?count+' distinct '+(count===1?'strike':'strikes')+' at this cut.':'');
  const steps=z.map(o=>{
   const ok=o.eligible,kind=o.r?.kind==='live'?'Live issue':o.r?.kind==='replay'?'Replay':slotStatus(o);
   return '<button data-t="'+o.start+'" aria-pressed="'+(choice===o)+'" class="dSlot'+(o.high?' hit':'')+'">'+
    '<span>'+hours(o)+'</span><b>'+(ok?pct(o.r.score):'—')+'</b>'+
    '<span class="dScale" aria-hidden="true"><i style="width:'+(ok?100*o.r.score:0)+'%"></i><b style="left:'+100*cutoff.EURUSD+'%"></b></span>'+
    '<span>'+esc(kind)+(o.high?' · High':'')+'</span></button>';
  }).join('');
  const line='<div class="dVerdict'+(hits.length?' match':'')+'"><b>'+summary+'</b><div>'+note+'</div></div>'+
   '<div class="dMeta">Select a six-hour window · EAT · Vertical marker shows the cutoff</div><div class="dSlots">'+steps+'</div>';
  let result='';
  if(!choice.eligible){
   result=blank(slotStatus(choice)+' · '+hours(choice)+' EAT. No level can qualify without a verified forecast.');
  }else{
   const r=choice.r,move=pips(r.symbol,r.move);
   const label='<b>'+hours(r)+' EAT</b> · '+hours(r,'UTC')+' UTC · '+(r.kind==='live'?'Issued '+dateText(r.computed,'EAT','second')+' EAT':earlier?'Historical MT5 replay':'Reconstructed '+dateText(r.computed,'EAT','second')+' EAT');
   result='<div class="dDetail"><div class="dFlex"><div>'+label+'</div>'+state(slotStatus(choice),choice.high?'good':'')+'</div>'+
     '<div class="dMeta">Starting bid '+px(r.symbol,r.bid)+' · Expansion size '+move.toFixed(1)+' pips · '+px(r.symbol,r.bid-r.move)+' to '+px(r.symbol,r.bid+r.move)+' · Hour reference '+pct(r.benchmark)+'</div>';
   if(choice.high){
    const near=choice.matches.filter(q=>q.within);
    result+='<p><b>Within one expansion move</b> &nbsp; '+(near.length?near.map(q=>q.strike+' ('+q.amount+')').join(' · '):'None')+'</p>'+
     table(['Matched EUR/USD strike','Notional','Pips from starting bid','Within one move'],choice.matches.map(q=>['<b>'+q.strike+'</b>',q.amount,ds(q.distance),q.within?state('Yes','good'):'No']));
   }else if(!earlier){
    const dist=pips('EURUSD',+board.levels[0][1]-r.bid);
    result+='<p>1.0775 was <b>'+ds(dist)+' pips</b> from the starting bid. The forecast was '+(100*(r.cutoff-r.score)).toFixed(2)+' percentage points below the cutoff.</p>';
   }else result+='<p>No matched strikes for this window.</p>';
   result+='</div>';
  }
  host.innerHTML=line+result;
  host.querySelectorAll('[data-t]').forEach(el=>el.onclick=()=>{
   selected[id]=Number(el.dataset.t);drawSlots(b);
   host.querySelector('[aria-pressed="true"]').focus({preventScroll:true});
  });
 }
 function refreshPanel(force=false){
  const a=by('boardFeed'),[label,tone]=quality();
  if(!a)return;
  const over=clock()>=stamp(board.cut);
  by('cutState').textContent=(frozen?'Snapshot · ':'')+(over?'Expired':'Before cut');
  a.innerHTML=state(label,tone);
  by('boardFoot').textContent=(data?'As of '+dateText(data.time,'EAT','second')+' EAT. ':'')+'Only EUR/USD has both a published strike and a frozen model. The USD/JPY and EUR/GBP amounts have no activity forecast.';
  by('forecastProvenance').textContent=data?'Model SHA-256 · '+data.model:'Private forecasts unavailable';
  const signature=(b,rows)=>windows(b,rows||[]).map(v=>[v.start,slotStatus(v),v.r?.score,v.r?.computed].join('/')).join(',');
  const key=[!!data,fetchError,signature(board,data?.rows),signature(archive,data?.reference)].join('|');
  if(force||drawn!==key){
   drawn=key;drawSlots(board);drawSlots(archive);
  }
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
 function render(force=false){
  const key=[data?.rows.length,data?.rows[0]?.start,data?.rows[0]?.computed,!!data].join('|');
  if(force||latestKey!==key){historyView();latestKey=key}
  dashboard();refreshPanel(force);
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
   el.remove();waiting=false;render();
  };
  document.head.append(el);
 }
 initForecast();initReport();
 if(frozen&&!accept(window.FX_PACKED))throw new Error('Invalid saved research snapshot');
 render(true);
 if(localPage){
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
