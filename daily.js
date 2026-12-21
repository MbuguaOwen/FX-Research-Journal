'use strict';
// No scores or reactions ever flow from this reader to the model or the report archive.
(()=>{
 const get=id=>document.getElementById(id);
 const saved=window.FX_SAVED===true;
 const local=!document.body.hasAttribute('data-public')&&(location.protocol==='file:'||['127.0.0.1','localhost','[::1]'].includes(location.hostname));
 const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
 const pair=s=>esc(s.slice(0,3)+'/'+s.slice(3));
 const stamp=(s,full=false)=>s?new Date(Date.parse(s)+10800000).toISOString().slice(full?0:11,full?19:16).replace('T',' '):'—';
 const sub=s=>'<span class="under">'+esc(s)+'</span>';
 const pc=x=>Number.isFinite(x)?(100*x).toFixed(2)+'%':'—';
 const disp=x=>x==null||x===''?'—':esc(x);
 const option=(v,label,active)=>'<option value="'+esc(v)+'" '+(v===active?'selected':'')+'>'+esc(label)+'</option>';
 const anchor=(href,label)=>'<a href="'+esc(href)+'" target="_blank" rel="noopener noreferrer">'+esc(label)+'</a>';
 const grid=(fields,rows)=>'<div class="dScroller" tabindex="0"><table class="deskTable"><thead><tr>'+fields.map(k=>'<th scope="col">'+esc(k)+'</th>').join('')+
    '</tr></thead><tbody>'+rows.map(row=>'<tr>'+row.map((v,i)=>'<td data-label="'+esc(fields[i])+'"><div>'+v+'</div></td>').join('')+'</tr>').join('')+'</tbody></table></div>';
 const signed=x=>(x>0?'+':'')+x.toFixed(1);
 const archive=get('expiries');
 if(!archive)return;
 if(!saved){
   const original=document.createElement('details');
   original.className='box';
   const title=document.createElement('summary');
   title.textContent='21 December 2026 · Original commentary and independent checks';
   original.append(title,...Array.from(archive.childNodes));
   archive.append(original);
 }
 const box=document.createElement('div');
 box.className='expiryPanel';
 archive.prepend(box);
 const study=get('dailyStudy');
 study.className='expiryPanel';
 const folder='private/expiries/';
 let data=null,selected='',day='',selection='',nearOnly=true,busy=false;
 function report(){
   const boards=(data?.boards||window.FX_PUBLIC_BOARDS||[]);
   const b=boards.find(q=>q.date===selected)||boards[0];
   if(!b)return;
   const prev=boards.filter(q=>q.coverage==='complete'&&q.date<b.date&&Date.parse(b.date)-Date.parse(q.date)<=30*86400000);
   const options=boards.map(q=>option(q.date,q.date+'  ·  '+(q.levels.length?q.levels.length+' levels':q.coverage),b.date)).join('');
   const status=b.coverage==='complete'?'Primary source checked':b.coverage==='partial'?'Partial · withheld from matching':b.coverage;
   const top=!(data||saved)?'Public archive · fixed sample':saved?'Private archive · saved copy':'Private archive · EAT';
   const summary='<div class="dHero"><div><small>'+top.toUpperCase()+'</small><h2>10 a.m. New York cut</h2><p>'+esc(b.date)+' · '+b.levels.length+' listed strikes · '+esc(status)+'</p></div>'+
      '<div class="dCut"><b>'+stamp(b.cut)+' EAT</b><span>'+(Date.now()>=Date.parse(b.cut)?'Cut passed':'Before cut')+'</span></div></div>'+
      '<section class="box"><div class="dFlex"><label>Report date <select id="boardDate">'+options+'</select></label><div class="dInline">'+
      (b.url?anchor(b.url,'InvestingLive'):'')+
      (b.images||[]).map((s,i)=>anchor(s,'Board '+(i+1))).join(' ')+
      (data&&b.checked?anchor(folder+b.date+'/report.html','Standalone report'):'')+
      '</div></div>';
   if(!b.url){
     box.innerHTML=summary+'<p>There is no verified board for this date. Earlier dates remain available in the archive. Missing information does not mean zero expiries.</p></section>';
   }else{
     const rows=b.levels.map(([s,k,c,a])=>{
      const factor=s.endsWith('JPY')?100:10000;
      const amt=parseFloat(a)*(a.endsWith('bn')?1000:1);
      const delta=b.spots[s]?signed((+k-Number(b.spots[s]))*factor):'—';
      const n=prev.filter(q=>q.levels.some(v=>s===v[0]&&+v[1]===+k)).length;
      const cluster=b.levels.some(([m,z,cc])=>m===s&&cc===c&&+k!==+z&&Math.abs(+k-Number(z))*factor<=15.000001);
      const notes=[!s.includes(c)?'Check currency':'',amt>=1000?'≥1bn':'',cluster?'Cluster':''].filter(Boolean).join(' · ');
      return [pair(s),'<b>'+esc(k)+'</b>',esc(c+' '+a),disp(b.spots[s]),delta,esc(notes||'—'),prev.length?n+'/'+prev.length:'—'];
     });
     box.innerHTML=summary+'<p class="dMeta">Published '+stamp(b.published,true)+' EAT · Revised '+stamp(b.modified,true)+' EAT'+(b.checked?' · Reviewed '+stamp(b.checked,true)+' EAT':'')+'</p>'+
      (rows.length?grid(['Pair','Strike','Amount','Board spot','Δ pips','Size and proximity','Prior boards'],rows):'<p>No exact strikes verified.</p>')+
      '<p>Size marks amounts of at least one billion in their own currency. A cluster has another strike within 15 pips on the same pair and currency. Nearby hedging may affect price into the cut. Gross amounts alone cannot indicate direction.</p>'+
      '<p class="dMeta">Prior boards count this exact strike on complete local reports in the previous 30 days. Empty listings remain unknown. The distance is measured from the source snapshot.</p>'+
      '<a href="#study" id="inspectBoard">View the separate strike study</a></section>';
     get('inspectBoard').onclick=()=>{day=b.date;selection='';research()};
   }
   get('boardDate').onchange=e=>{selected=e.target.value;report()};
 }
 function research(){
   if(!data){
      study.innerHTML='<section class="box"><h2>Forward strike observations</h2><p>The private journal holds the window register and reactions. The public archive contains source facts and the published <a href="PROTOCOL_daily_expiries.md">research rules</a>.</p></section>';
      return;
   }
   const dates=data.boards.map(b=>b.date);
   const date=dates.includes(day)?day:dates[0];
   const windows=data.windows.filter(x=>x.date===date);
   const matches=windows.filter(x=>x.decision==='Matched');
   const last=data.windows.find(x=>x.decision==='Matched');
   const high=windows.filter(x=>Number.isFinite(x.score)&&x.score>=x.cutoff);
   const forward=data.windows.filter(x=>x.origin==='Forward'&&x.decision==='Matched');
   const latest=matches.find(w=>w.selection===selection)||matches[0];
   const board=data.boards.find(b=>b.date===date);
   const options=dates.map(d=>option(d,d,d===date?d:'')).join('');
   const early=date<'2026-12-22';
   const stale=!saved&&Date.now()-Date.parse(data.worker||data.time)>12*60000;
   let view='<div class="dHero"><div><small>STRIKE STUDY &nbsp; / &nbsp; EXPLORATORY</small><h2>What happened before the cut?</h2><p>'+forward.length+' forward matches · Trial on hold · Excluded from model reports</p></div>'+
       '<div class="dCut"><b>'+esc(stale?'Check worker':saved?'Saved copy':'Research only')+'</b><span>'+stamp(data.worker||data.time,true)+' EAT</span></div></div>'+
       '<section class="box"><div class="dFlex"><label>Expiry date <select id="pathDay">'+options+'</select></label>'+
       (last?'<button id="jumpMatch">Latest match · '+esc(last.date)+'</button>':'')+'</div>'+
       '<p><b>'+esc(date)+'</b> · '+windows.length+' windows checked · '+high.length+' at cutoff or higher · '+matches.length+' with strikes · Cut '+stamp(board?.cut)+' EAT</p>'+
       (early?'<p class="dMeta">Pre-launch review. Source evidence was archived later. These windows cannot establish advance notice.</p>':'')+
       (windows.length?'<details id="windowAudit" '+(!matches.length?'open':'')+'><summary>Forecast and exclusion log</summary>'+
       grid(['Market','Start EAT','Origin','Probability','Cutoff','Decision'],windows.map(x=>[pair(x.market),stamp(x.start),esc(x.origin)+sub(x.kind),pc(x.score),pc(x.cutoff),esc(x.status)]))+'</details>':
       '<p>No eligible hourly records are available yet. Only six-hour windows with the cut strictly inside are screened.</p>')+'</section>';
   if(latest){
      const all=data.levels.filter(q=>q.selection===latest.selection);
      const list=all.filter(q=>!nearOnly||q.near);
      view+='<section class="box"><div class="expiryFilters"><label>Window · EAT<select id="pathWindow">'+matches.map(q=>option(q.selection,
             q.market+' · '+stamp(q.start)+' – '+stamp(q.end)+' · '+pc(q.score)+' · '+q.origin,latest.selection)).join('')+
             '</select></label><label>Levels<select id="pathScope">'+option('near','Nearby ('+all.filter(q=>q.near).length+')',nearOnly?'near':'')+
             option('all','All listed ('+all.length+')',nearOnly?'':'all')+'</select></label></div>'+
          '<p>Start bid <b>'+Number(latest.bid).toFixed(5)+'</b> · Range ±'+Number(latest.move_pips).toFixed(1)+' pips · From '+stamp(latest.from_utc)+' EAT · '+esc(latest.status)+'</p>'+
          (list.length?grid(['Strike','Amount','Δ pips','Touch EAT','Reaction','Minutes','Back / through (pips)'],list.map(q=>[
             '<b>'+esc(q.strike)+'</b>'+sub(q.role),esc(q.currency+' '+q.amount),signed(q.pips),stamp(q.touch),
             '<b>'+esc(q.reaction||latest.status)+'</b>'+sub(q.reason||''),disp(q.resolution_min),disp(q.mfe_pips)+' / '+disp(q.mae_pips)
          ])):'<p>No strike within the starting range. Choose All listed for the other levels.</p>');
      const cmp=all.find(q=>q.mirror);
      if(cmp)view+='<p>Equal-distance comparison at '+esc(cmp.mirror)+' · '+disp(cmp.mirror_reaction||latest.status)+' · Touch '+stamp(cmp.mirror_touch)+' EAT'+(cmp.mirror_reason?' · '+esc(cmp.mirror_reason):'')+'</p>';
      view+='<p class="dMeta">A touch enters the one-pip zone. A move of five pips back to the starting side first is a bounce. Through means the opposite side was reached first. Follow-up lasts up to 30 minutes or the cut. Same-bar uncertainty stays ambiguous. Overlapping hours reuse price moves.</p></section>';
   }
   view+='<div class="links">'+anchor('PROTOCOL_daily_expiries.md','Forward rules')+anchor(folder+'windows.csv','All windows CSV')+
       anchor(folder+'level_paths.csv','All levels CSV')+anchor(folder+'boards.csv','Source rows CSV')+'</div>';
   study.innerHTML=view;
   get('pathDay').onchange=e=>{day=e.target.value;selection='';research()};
   if(last)get('jumpMatch').onclick=()=>{day=last.date;selection=last.selection;research()};
   if(latest){
      get('pathWindow').onchange=e=>{selection=e.target.value;research()};
      get('pathScope').onchange=e=>{nearOnly=e.target.value==='near';research()};
   }
 }
 function accept(x){
   if(!x||x.scope!=='private-study'||x.schema!==1||!Array.isArray(x.boards)||!Array.isArray(x.windows)||
      !Array.isArray(x.levels)||!x.boards.every(b=>/^\d{4}-\d{2}-\d{2}$/.test(b.date)&&[b.url,...(b.images||[])].filter(Boolean).every(s=>
       /^https:\/\/(?:images\.|www\.)?investinglive\.com\//i.test(s))))return;
   if(data?.time===x.time&&data?.worker===x.worker)return;
   data=x;report();research();
 }
 function refresh(){
   if(saved||!local||busy||document.hidden)return;
   busy=true;
   const js=document.createElement('script');
   window.FX_DAILY=null;
   js.onload=js.onerror=()=>{busy=false;js.remove();accept(window.FX_DAILY);window.FX_DAILY=null};
   js.src='./private/expiries/journal.js?t='+Date.now();
   document.head.append(js);
 }
 if(saved)accept(window.FX_DAILY);
 else{
   report();research();
   if(local){refresh();setInterval(refresh,60000);get('refresh')?.addEventListener('click',refresh);
     document.addEventListener('visibilitychange',refresh)}
 }
})();
