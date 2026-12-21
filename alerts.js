'use strict';
/* Read-only presentation. No trial reader, signal generation, broker or outbound API. */
(()=>{
 const root=id('alerts'),current=()=>location.hash==='#alerts';
 const zone='Africa/Nairobi',freshFor=180000;
 // Approval can only be added in a separately reviewed build. The held trial never supplies this feed.
 const approvedAlertSource=null;
 const cutoffs={EURUSD:0.59737045915335,USDCAD:0.652816576808851,XAUUSD:0.5757000593169241};
 const rate=x=>fmt(100*x,2)+'%';
 const windowTime=d=>when(d)+' EAT'+sub(when(d,true)+' UTC');
 let liveRows=[],livePage=0,marketRead=false,marketPrimed=false;
 const marketSeen=new Set();
 let data=null,history=null,unavailable=false,loading=false,initial=true,priorState='',historyError=false;
 let seen=new Set(),unread=0,audio=null,sound=false,timer=null;
 let logPage=0,replayPage=0,logRows=[],replayRows=[];
 const stored=(key,def)=>{try{return localStorage.getItem('journal.'+key)||def}catch{return def}};
 const remember=(key,val)=>{try{localStorage.setItem('journal.'+key,val)}catch{}};
 const limit=()=>Number(id('rowsLimit').value);
 const when=(d,utc=false,s=false)=>{
  const fmt=new Intl.DateTimeFormat('en-GB',{timeZone:utc?'UTC':zone,month:'short',day:'2-digit',year:'numeric',hourCycle:'h23',hour:'2-digit',minute:'2-digit',...(s?{second:'2-digit'}:{})});
  return fmt.format(new Date(d)).replace(',','');
 };
 const sub=s=>'<span class="sub">'+esc(s)+'</span>';
 const statusPill=()=>'<span class="alertDot"></span>';
 function frame(){
  root.innerHTML='<section class="watchPanel"><div class="watchStatus"><div class="healthLabel">'+statusPill()+'<span id="watchMode">Checking local feed</span></div><h2 id="watchHeadline">Health notices</h2><div id="watchInfo"></div></div>'+
   '<div class="watchPolicy"><span>Model alerts</span><b id="marketStatus">Off</b><span id="marketReason">Trial on hold &middot; <a href="#protocol">Review rules</a></span></div>'+
   '<div class="watchActions"><button type="button" id="soundToggle" aria-pressed="false">Sound off</button><button type="button" id="previewNotice">Test banner</button></div></section>'+
   '<div class="alertBar"><label>Show <select id="rowsLimit" aria-label="Recent items per log"><option value="10">Last 10</option><option value="5">Last 5</option></select></label><span id="alertRefresh" class="muted"></span></div>'+
   '<div id="modelLog" hidden>'+box('Model alert log','<div id="modelRows"></div><div class="logFoot" id="modelFoot"></div>','Shows only notices issued by an authorized alert source. Forecasts describe range expansion in either direction.')+'</div>'+
   box('Health log','<div id="noticeRows"></div><div class="logFoot" id="noticeFoot"></div>',
    'Actual health messages are listed separately from checks made during setup. New messages appear on any open journal page.',
    '<select id="noticeScope" aria-label="Health log category"><option value="live">Real notices</option><option value="test">Tests only</option></select>')+
   box('Historical threshold crossings','<div class="archiveNotes"><span class="replayFlag">Replay only</span><span id="historySummary"></span></div>'+
    '<div id="windowRows"></div><div class="logFoot" id="windowFoot"></div><button id="previewWindow" hidden>Preview latest crossing</button>'+
    '<details><summary>How to read these windows</summary><p>Each row is a 2025 Dukascopy forecast at the window start that met or exceeded its frozen 2024 cutoff. The six-hour window starts at the timestamp shown. Simultaneous starts use instrument order. Adjacent hours can overlap.</p>'+
    '<p>The hour reference is the original 2024 weekday-hour rate. The gap is measured in percentage points above the cutoff. The optional release list uses the revised historical calendar. No outcome was used for ranking. No alert was sent from a replay.</p></details>','',
    '<select id="crossMarket" aria-label="Filter historical crossings"><option value="all">All markets</option>'+['EURUSD','USDCAD','XAUUSD'].map(s=>'<option value="'+s+'">'+pair(s)+'</option>').join('')+'</select>');
  const initialLimit=stored('alertsLimit','10');
  id('rowsLimit').value=initialLimit==='5'?'5':'10';
  id('rowsLimit').onchange=()=>{remember('alertsLimit',limit());livePage=logPage=replayPage=0;logs();crossings();modelLog()};
  const prev=stored('crossMarket','all');
  if(['all','EURUSD','USDCAD','XAUUSD'].includes(prev))id('crossMarket').value=prev;
  id('crossMarket').onchange=()=>{remember('crossMarket',id('crossMarket').value);replayPage=0;crossings()};
  id('noticeScope').onchange=()=>{logPage=0;logs()};
  id('soundToggle').onclick=async()=>{
   try{
    if(!sound){audio??=new AudioContext();await audio.resume()}
    sound=!sound;
    id('soundToggle').setAttribute('aria-pressed',String(sound));
    id('soundToggle').textContent=sound?'Sound on':'Sound off';
    if(sound)ring();
   }catch{sound=false;id('soundToggle').textContent='Sound unavailable'}
  };
  id('previewNotice').onclick=()=>present('Preview only','Alert banner test','No alert logged or sent. Sound applies to this tab only.');
  id('previewWindow').onclick=()=>{if(replayRows.length)showCrossing(replayRows[0],true)};
  id('dismissNotice').onclick=()=>{id('noticeToast').hidden=true};
  if(!local){id('soundToggle').hidden=true;id('previewNotice').hidden=true;id('noticeScope').disabled=true;id('crossMarket').disabled=true;id('rowsLimit').disabled=true}
 }
 function ring(){
  if(!sound||!audio||audio.state!=='running')return;
  const osc=audio.createOscillator(),gain=audio.createGain(),t=audio.currentTime;
  osc.type='sine';osc.frequency.setValueAtTime(660,t);osc.frequency.setValueAtTime(880,t+.14);
  gain.gain.setValueAtTime(.0001,t);gain.gain.exponentialRampToValueAtTime(.06,t+.025);gain.gain.exponentialRampToValueAtTime(.0001,t+.48);
  osc.connect(gain);gain.connect(audio.destination);osc.start(t);osc.stop(t+.5);
 }
 function present(type,title,stamp){
  id('toastType').textContent=type;id('toastTitle').textContent=title;id('toastStamp').textContent=stamp;
  id('noticeToast').hidden=false;clearTimeout(timer);timer=setTimeout(()=>id('noticeToast').hidden=true,14000);ring();
 }
 function count(){
  if(current()&&!document.hidden){unread=0}
  id('alertCount').textContent=String(unread);id('alertCount').hidden=!unread;
 }
 function health(){
  const valid=t=>{const delta=Date.now()-Date.parse(t);return Number.isFinite(delta)&&delta>=-15000&&delta<=freshFor};
  const stale=data&&(!valid(data.exported)||!valid(data.checked));
  const mode=!local?'public':unavailable?'offline':!data?'wait':stale?'stale':
     data.healthy!==true?'attention':data.missing||data.invalid?'partial':'live';
  const copy={
   public:['Local access only','Open on the research PC','Private alerts and logs stay on that computer.','Alerts'],
   offline:['Feed unavailable','Cannot refresh alerts','The last available records may be out of date.','Feed offline'],
   wait:['Checking local feed','Loading health notices','Reading the latest local update.','Checking'],
   stale:['Stale update','Check the health feed','No current health check within three minutes.','Stale feed'],
   attention:['Check required','Recorder needs attention','Inspect the local monitor and investor access.','Check feed'],
   partial:['Incomplete log','Some records are unavailable','Check the local health logs for gaps.','Log incomplete'],
   live:['Live health feed','Recorder healthy','Latest check '+(data?.checked?when(data.checked,false,true)+' EAT':'')+'.','Alerts live']
  }[mode];
  root.querySelector('.watchPanel').dataset.mode=mode;
  id('watchMode').textContent=copy[0];id('watchHeadline').textContent=copy[1];id('watchInfo').textContent=copy[2];
  id('alertPill').dataset.mode=mode;id('alertState').textContent=copy[3]+(unread?' ('+unread+')':'');
  id('alertRefresh').textContent=local?(data?'Feed updated '+when(data.exported,false,true)+' EAT':'No health snapshot yet')+' · Check every 15s':'Offline archive';
  if(priorState&&priorState!==mode&&priorState!=='wait'&&priorState!=='public'&&mode!=='wait'){
   present('Feed status',copy[1],copy[2]);
  }
  priorState=mode;
 }
 function pageFooter(el,offset,total,setPage,download){
  const end=Math.min(total,offset+limit());
  el.innerHTML='<span>'+(total?(offset+1)+'–'+end+' of '+num(total):'0 records')+'</span>'+(total?'<div><button data-nav="newer" '+(!offset?'disabled':'')+'>Newer</button><button data-nav="older" '+(end>=total?'disabled':'')+'>Older</button><button data-nav="export">Save visible CSV</button></div>':'');
  el.onclick=e=>{const k=e.target.dataset.nav;if(k==='export')download();if(k==='newer'||k==='older')setPage(k==='newer'?-1:1)};
 }
 function csvFile(name,cols,rows){
  const quote=x=>'"'+String(x??'').replace(/^[=+@-]/,"'$&").replaceAll('"','""')+'"';
  const csv=[cols,...rows].map(row=>row.map(quote).join(',')).join('\r\n')+'\r\n';
  const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'}));a.download=name+'.csv';
  a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000);
 }
 function labelCells(container){
  const heads=all('#'+container+' th').map(el=>el.innerText);
  for(const r of all('#'+container+' tbody tr'))[...r.cells].forEach((el,i)=>el.dataset.label=heads[i]);
 }
 function logs(){
  const tests=id('noticeScope').value==='test';
  const allRows=(data?.events||[]).filter(x=>x.test===tests);
  const offset=logPage*limit();logRows=allRows.slice(offset,offset+limit());
  id('noticeRows').innerHTML=logRows.length?table('Message|Time · EAT|Time · UTC|Source|Delivery',logRows.map(r=>[
    esc(r.title)+(r.symbol?sub(pair(r.symbol)):'')+(tests?sub('Test'):''),
    when(r.time,false,true),when(r.time,true,true),esc(r.source),badge(r.status,r.status==='Confirmed'?'green':r.status==='Unconfirmed'?'amber':'')
  ]),'text'):'<p class="emptyLog">'+(!local?'Health messages are available only in the local journal.':data?'No matching records.':'No local health records loaded.')+'</p>';
  labelCells('noticeRows');
  pageFooter(id('noticeFoot'),offset,allRows.length,d=>{logPage+=d;logs()},()=>csvFile(tests?'health-tests':'health-notices',
    ['category','notice','symbol','time_utc','time_eat','source','delivery'],logRows.map(r=>[tests?'test':'health',r.title,r.symbol,r.time,when(r.time,false,true)+' EAT',r.source,r.status])));
 }
 function releases(r){
  const t=Date.parse(r.start),end=Date.parse(r.end);
  return H.releases.filter(v=>Date.parse(v.utc)>=t&&Date.parse(v.utc)<end).map(v=>v.release+' '+when(v.utc,true).slice(-5)+' UTC').join(' / ')||'None covered';
 }
 function crossings(){
  const marketKey=id('crossMarket').value;
  const series=(history?.history||[]).filter(r=>marketKey==='all'||r.symbol===marketKey);
  const offset=replayPage*limit();replayRows=series.slice(offset,offset+limit());
  id('historySummary').textContent=history?num(series.length)+' crossings in 2025 · 0 in '+num(history.decForecasts)+' forecasts on 14–18 Dec 2026 · No messages sent':'Historical examples only';
  id('previewWindow').hidden=!replayRows.length;
  id('previewWindow').textContent=offset?'Preview first crossing on this page':'Preview latest crossing';
  id('windowRows').innerHTML=replayRows.length?table('Market|Window start|Six-hour end|Forecast|Cutoff|Above cutoff|Hour reference',replayRows.map(r=>[
    pair(r.symbol),windowTime(r.start),windowTime(r.end),'<b>'+rate(r.score)+'</b>',rate(r.threshold),signed(100*(r.score-r.threshold),2)+' pp',rate(r.benchmark)
  ]),'text alertGrid'):'<p class="emptyLog">'+(!local?'Private replay rows stay on the research PC.':historyError?'The local replay file is unavailable.':'Loading the archived forecasts.')+'</p>';
  labelCells('windowRows');
  pageFooter(id('windowFoot'),offset,series.length,d=>{replayPage+=d;crossings()},()=>csvFile('replay-only-'+marketKey+'-2025',
    ['scope','instrument','start_utc','start_eat','end_utc','end_eat','forecast','cutoff','gap_percentage_points','hour_reference','historical_calendar','notification_sent'],
    replayRows.map(r=>['Historical replay only',r.symbol,r.start,when(r.start)+' EAT',r.end,when(r.end)+' EAT',r.score,r.threshold,100*(r.score-r.threshold),r.benchmark,releases(r),'No'])));
 }
 function showCrossing(r,preview){
  present(preview?'Historical preview · No alert sent':'Range expansion notice',
    pair(r.symbol)+' · '+rate(r.score)+' forecast · '+rate(r.threshold)+' cutoff',
    when(r.start)+' to '+when(r.end)+' EAT · Six hours · Direction unspecified');
 }
 function modelLog(){
  if(!approvedAlertSource)return;
  const offset=livePage*limit(),rows=liveRows.slice(offset,offset+limit());
  id('modelRows').innerHTML=rows.length?table('Market|Issued · EAT|Window start|Six-hour end|Forecast|Cutoff|Hour reference',rows.map(r=>[
   pair(r.symbol),when(r.issued,false,true),windowTime(r.start),windowTime(r.end),rate(r.score),rate(r.threshold),rate(r.benchmark)
  ]),'text alertGrid'):'<p class="emptyLog">No model alerts recorded.</p>';
  labelCells('modelRows');
  pageFooter(id('modelFoot'),offset,liveRows.length,d=>{livePage+=d;modelLog()},()=>csvFile('model-notices',
   ['instrument','issued_utc','start_utc','end_utc','forecast','cutoff','hour_reference'],
   rows.map(r=>[r.symbol,r.issued,r.start,r.end,r.score,r.threshold,r.benchmark])));
 }
 function receiveModelNotices(){
  // A passive display of previously issued notices. No scoring, alert creation or trial-log access.
  if(!approvedAlertSource||!local||marketRead)return;
  marketRead=true;
  loadScript('market_notices','FX_MARKET_NOTICES',payload=>{
   marketRead=false;
   const now=Date.now(),age=now-Date.parse(payload?.exported);
   id('marketReason').textContent='Separate notification feed';
   if(payload?.schema!==1||payload.mode!=='issued-notices'||payload.approval!==approvedAlertSource||
      !Number.isFinite(age)||age<0||age>freshFor||!Array.isArray(payload.rows)){
    id('marketStatus').textContent='Unavailable';return;
   }
   const byHour=new Map();
   for(const row of payload.rows){
    if(!row||!Object.hasOwn(cutoffs,row.symbol)||typeof row.issued!=='string'||typeof row.start!=='string')continue;
    const {symbol,start,issued,score,benchmark}=row;
    const threshold=cutoffs[symbol],t=Date.parse(start),sent=Date.parse(issued);
    if(![start,issued].every(s=>/(Z|\+00:00)$/.test(s))||!Number.isFinite(t)||!Number.isFinite(sent)||
       t%3600000!==0||sent<t||sent>=t+120000||sent>now||row.threshold!==threshold||
       !Number.isFinite(score)||score<threshold||score>1||!Number.isFinite(benchmark)||benchmark<0||benchmark>1)continue;
    const key=symbol+'@'+t;
    if(!byHour.has(key))byHour.set(key,{key,symbol,start,issued,score,benchmark,threshold,end:new Date(t+21600000).toISOString()});
   }
   const recent=[...byHour.values()].sort((a,b)=>Date.parse(b.issued)-Date.parse(a.issued)||a.symbol.localeCompare(b.symbol));
   const added=recent.filter(r=>!marketSeen.has(r.key)&&now-Date.parse(r.issued)<=freshFor);
   recent.forEach(r=>marketSeen.add(r.key));
   id('marketStatus').textContent='Connected';id('modelLog').hidden=false;
   if(added.length)livePage=0;
   liveRows=recent;modelLog();
   if(marketPrimed&&added.length){unread+=added.length;showCrossing(added[0],false);count();health()}
   marketPrimed=true;
  });
 }
 function loadScript(file,key,done){
  if(!local)return;
  const el=document.createElement('script');el.src='./private/'+file+'.js?time='+Date.now();
  window[key]=undefined;
  el.onload=()=>{el.remove();done(window[key])};el.onerror=()=>{el.remove();done(null)};
  document.head.append(el);
 }
 function refresh(){
  if(!local||loading)return;
  receiveModelNotices();
  loading=true;
  loadScript('alerts','FX_ALERTS',next=>{
   loading=false;
   if(next?.schema!==1||next.mode!=='health-only'||!Array.isArray(next.events)){
    unavailable=true;health();return;
   }
   unavailable=false;
   if(!data||next.exported!==data.exported){
    const changed=!data||next.events.length!==data.events.length||next.events.some((e,i)=>e.id!==data.events[i]?.id);
    const fresh=next.events.filter(x=>!x.test&&!seen.has(x.id));
    next.events.forEach(e=>seen.add(e.id));data=next;
    if(changed){logPage=0;logs()}
    if(!initial&&fresh.length){
     const newest=fresh[0];unread+=fresh.length;
     present(fresh.length===1?'Health notice':fresh.length+' new health notices',newest.title,when(newest.time,false,true)+' EAT · '+newest.status);
    }
    initial=false;
   }
   count();health();
  });
 }
 function loadArchive(){
  if(!local||history)return;
  loadScript('crossings','FX_CROSSINGS',next=>{
   if(next?.schema===1&&next.mode==='replay-only'&&Array.isArray(next.history)){history=next;historyError=false}
   else historyError=true;
   crossings();
  });
 }
 frame();logs();crossings();health();
 if(local){
  refresh();if(current())loadArchive();
  setInterval(()=>{health();refresh()},15000);
  id('refresh').addEventListener('click',()=>{refresh();if(current())loadArchive()});
  const visit=()=>{if(!document.hidden){count();health();refresh();if(current())loadArchive()}};
  window.addEventListener('hashchange',visit);document.addEventListener('visibilitychange',visit);
 }
})();
