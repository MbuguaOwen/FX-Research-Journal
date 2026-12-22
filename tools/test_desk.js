'use strict';
/* Deterministic checks. The optional private test only reads the exported snapshot. */
const assert=require('node:assert/strict');
const path=require('node:path');
const fs=require('node:fs');
const dir=path.join(__dirname,'..');
global.window={};
require(path.join(dir,'expiry.js'));
const {archive,board,valid,canUse,matched,levels,windows,pips,cutoff}=window.FX_BOARD;
const time=(h,s=0)=>new Date(Date.UTC(2026,11,21,h,0,s)).toISOString();
const test=(hour,symbol='EURUSD')=>({symbol,kind:'live',start:time(hour),end:time(hour+6),
  lastBar:time(hour,-60),computed:time(hour,30),score:cutoff[symbol],cutoff:cutoff[symbol],bid:1.0735,move:.004});
assert.equal(board.levels.length,8);
assert.equal(new Set(board.levels.map(q=>q.join('/'))).size,8);
assert.equal(new Set(board.levels.map(q=>q[0])).size,3);
assert.deepEqual(board.levels.map(([s,k])=>Math.round(pips(s,+k-Number(board.spot[s])))),[93,-184,-169,16,66,-46,14,69]);
assert.equal(Date.parse(board.cut),Date.parse('2026-12-21T10:00:00-05:00'));
assert.equal(Date.parse(board.cut),Date.parse('2026-12-21T18:00:00+03:00'));
assert.deepEqual(Array.from({length:24},(_,h)=>h).filter(h=>canUse(board,test(h))),[10,11,12,13,14]);
assert.equal(canUse({...board,published:time(10,1)},test(10)),false);
assert.equal(canUse({...board,published:time(10)},test(10)),true);
assert.equal(canUse(board,test(10,'USDCAD')),false);
assert.equal(canUse(board,test(10,'XAUUSD')),false);
assert.equal(matched(board,test(10)),true);
assert.equal(matched(board,{...test(10),score:cutoff.EURUSD-1e-9}),false);
assert.equal(valid({...test(10),score:1.01}),false);
assert.equal(valid({...test(10),lastBar:time(10)}),false);
assert.equal(valid({...test(10),kind:'missed'}),false);
assert.equal(valid({...test(10),kind:'reconstructed',original_kind:'missed',source:'MT5'}),true);
assert.equal(valid({...test(10),kind:'reconstructed',original_kind:'live',source:'MT5'}),false);
assert.equal(valid({...test(10),kind:'reconstructed',original_kind:'missed',source:'unknown'}),false);
assert.equal(valid({...test(10),computed:time(10,119)}),true);
assert.equal(valid({...test(10),computed:time(10,120)}),false);
assert.equal(valid({...test(10),computed:time(10,-1)}),false);
assert.equal(valid({...test(10),cutoff:.5974}),false);
assert.equal(valid({...test(10),start:time(10,1),end:time(16,1)}),false);
assert.equal(canUse(archive,test(10)),false);
assert.equal(levels(board,test(14)).length,1);
assert.equal(levels(board,test(14))[0].strike,'1.0775');
assert.equal(levels(board,test(14))[0].within,true);
assert.equal(levels(board,{...test(14),move:.0039})[0].within,false);
assert.equal(levels(board,{...test(14),score:0}).length,0);
assert.deepEqual(windows(board,[]).map(z=>z.eligible),[false,false,false,false,false]);
assert.deepEqual(windows(board,[test(14),test(9),test(15),test(10)]).map(z=>z.high),[true,false,false,false,true]);
console.log('Verified the board, clock boundaries, source publication, model cutoffs, price units and missing hours.');
if(process.argv.includes('--private')){
 const raw=fs.readFileSync(path.join(dir,'private','forecast_view.js'),'utf8').trim();
 const prefix='window.FX_FORECAST_VIEW=';
 assert(raw.startsWith(prefix)&&raw.endsWith(';'));
 const feed=JSON.parse(raw.slice(prefix.length,-1));
 assert.equal(feed.scope,'research-display');
 assert.equal(feed.model,'473d7fa940ad1ed90c79aad520502752d775406eba695863d3897ed695703087');
 const rows=feed.rows;
 const seen=new Set();
 for(const r of rows){
  const k=r.symbol+'@'+Date.parse(r.start);
  assert(!seen.has(k));seen.add(k);
  if(r.kind==='missed'){assert(!('score' in r));continue}
  assert(valid(r));assert.equal(r.high,r.score>=r.cutoff);
  if(r.kind==='live')assert(Date.parse(r.start)>=Date.parse(feed.firstLive));
  if(r.kind==='replay')assert(Date.parse(r.start)<Date.parse(feed.firstLive));
 }
 assert.equal(rows.filter(r=>r.kind==='replay').length,39);
 const replay=windows(archive,feed.reference);
 assert.deepEqual(replay.map(q=>q.high),[true,true,true,true,false]);
 assert.deepEqual(replay[0].matches.filter(q=>q.within).map(q=>q.strike),['1.0875','1.0900','1.0830','1.0820']);
 assert.equal(replay.flatMap(q=>q.matches).length,44);
 const run=windows(board,rows);
 assert(run.slice(0,4).every(q=>q.eligible&&q.r.kind==='replay'));
 assert(!run[4].r||run[4].r.kind!=='replay');
 console.log('Private feed checked.',rows.length,'records.',run.filter(q=>q.eligible).length,'scored,',run.filter(q=>q.high).length,'qualifying windows for 21 December.');
}
