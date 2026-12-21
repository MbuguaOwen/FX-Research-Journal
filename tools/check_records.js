'use strict';
// Run with Node on the research computer. No external services or dependencies.
const fs=require('node:fs'),assert=require('node:assert/strict'),path=require('node:path'),crypto=require('node:crypto');
const get=name=>fs.readFileSync(path.resolve(__dirname,'..',name),'utf8');
const hash=name=>crypto.createHash('sha256').update(get(name)).digest('hex');
const parse=(name,key)=>{
 const raw=get('private/'+name+'.js').trim(),p='window.'+key+'=';
 assert(raw.startsWith(p)&&raw.endsWith(';'));
 return JSON.parse(raw.slice(p.length,-1));
};
const reg=JSON.parse(get('expiry_registration.json')),lock=JSON.parse(get('private/study/selection_lock.json'));
assert.equal(hash(reg.file),reg.sha256);assert.equal(lock.protocol,reg.sha256);
const log=parse('prediction_archive','FX_RECORDS'),feed=parse('forecast_view','FX_FORECAST_VIEW');
assert.equal(log.study.selection,lock.files['selection.csv']);
assert.equal(log.model,feed.model);
assert.equal(log.rows.length,37583);
const all=new Set(),ids=new Set();
const key=(symbol,feed,s)=>symbol+'|'+feed+'|'+Date.parse(s);
for(const r of log.rows){
 const k=key(r[0],r[1],r[3]);assert(!all.has(k));all.add(k);
 if(r[4]!=null)assert(r[4]>=0&&r[4]<=1);
 if(r[5]!=null&&r[4]>=r[5]&&r[2]!=='Training')ids.add(r[0]+'|'+r[3]);
}
assert.equal(ids.size,836);
assert.equal(log.rows.filter(x=>x[2]!=='Training'&&x[5]!=null&&x[4]>=x[5]).length,909);
for(const r of feed.rows){
 const k=key(r.symbol,'MT5',r.start);assert(!all.has(k));all.add(k);
 if(r.kind==='missed'){assert(!('score' in r));continue}
 assert.equal(r.high,r.score>=r.cutoff);
}
assert.equal(log.study.details.length,48);
assert.equal(log.study.dates,new Set(log.study.details.map(x=>x.date)).size);
assert.equal(log.study.nearby.length,97);
for(const [s,counts] of Object.entries(log.study.summary)){
 const a=log.study.details.filter(r=>r.symbol===s);
 const m=counts.overall;
 assert.equal(m.n,a.length);assert.equal(m.n,m.both+m.neither+m.onlyStrike+m.onlyMirror);
 for(const r of a){
  assert(Math.abs((+r.mirror + +r.strike)/2-Number(r.bid))<1e-8);
  assert(Math.abs(Number(r.distance_pips))<=Number(r.move_pips));
  assert(Date.parse(r.published)<=Date.parse(r.start)&&Date.parse(r.start)<Date.parse(r.cut));
  assert(Date.parse(r.cut)<Date.parse(r.start)+21600000);
  assert.equal(+r.missing,0);
 }
}
console.log('Register and strike study checked.',all.size,'unique market, feed and hour keys.');
