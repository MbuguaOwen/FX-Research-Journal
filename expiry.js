'use strict';
/* Only dated InvestingLive rows. Board spot is a publication snapshot.
   No level is ever assigned to another instrument or to the next trading day. */
(()=>{
 const board={
  date:'2026-12-21',published:'2026-12-21T05:59:46Z',cut:'2026-12-21T15:00:00Z',
  report:'2026-12-21T12:54:00Z',article:'https://investinglive.com/orders/fx-option-expiries-for-21-december-10am-new-york-cut/',
  image:'https://investinglive.com/cms/media/images/FXO%20211226.jpg',
  spot:{EURUSD:'1.0682',USDJPY:'161.84',GBPUSD:'1.2774',USDCHF:'0.8672',USDCAD:'1.4405',AUDUSD:'0.6472',NZDUSD:'0.5358',EURGBP:'0.8361'},
  levels:[
   ['EURUSD','1.0775','€580m'],
   ['USDJPY','160.00','$1.3bn'],['USDJPY','160.15','$1.0bn'],['USDJPY','162.00','$621m'],['USDJPY','162.50','$2.5bn'],
   ['EURGBP','0.8315','€902m'],['EURGBP','0.8375','€1.2bn'],['EURGBP','0.8430','€900m']
  ]
 };
 const archive={
  date:'2026-12-10',published:'2026-12-10T06:23:46Z',cut:'2026-12-10T15:00:00Z',
  article:'https://investinglive.com/orders/fx-option-expiries-for-10-december-10am-new-york-cut/',
  image:'https://investinglive.com/cms/media/images/FXO%20101226.jpg',
  spot:{EURUSD:'1.0881'},
  levels:[['1.0740','€1.2bn'],['1.0750','€890m'],['1.0785','€1.0bn'],['1.0800','€2.9bn'],
   ['1.0820','€685m'],['1.0830','€3.1bn'],['1.0875','€573m'],['1.0900','€4.4bn'],
   ['1.0925','€1.3bn'],['1.0945','€590m'],['1.0950','€2.1bn']].map(r=>['EURUSD',...r])
 };
 const times={eur:0.59737045915335,cad:0.652816576808851,gold:0.5757000593169241};
 const cutoff={EURUSD:times.eur,USDCAD:times.cad,XAUUSD:times.gold};
 const valid=r=>!!r&&Object.hasOwn(cutoff,r.symbol)&&['live','replay','reconstructed'].includes(r.kind)
   &&r.cutoff===cutoff[r.symbol]&&Number.isFinite(r.score)&&r.score>=0&&r.score<=1
   &&Date.parse(r.end)-Date.parse(r.start)===21600000&&Date.parse(r.start)%3600000===0
   &&Date.parse(r.lastBar)===Date.parse(r.start)-60000&&Number.isFinite(r.move)&&r.move>0
   &&Number.isFinite(r.bid)&&r.bid>0
   &&(r.kind!=='live'||(Date.parse(r.computed)>=Date.parse(r.start)&&Date.parse(r.computed)-Date.parse(r.start)<120000))
   &&(r.kind!=='reconstructed'||(r.original_kind==='missed'&&['MT5','Dukascopy'].includes(r.source)));
 function canUse(b,r){
  if(!valid(r))return false;
  const start=Date.parse(r.start),cut=Date.parse(b.cut);
  return Date.parse(b.published)<=start&&start<cut&&cut<Date.parse(r.end)
    &&b.levels.some(q=>q[0]===r.symbol);
 }
 const matched=(b,r)=>canUse(b,r)&&r.score>=r.cutoff;
 const pips=(s,v)=>v*(s.endsWith('JPY')?100:10000);
 function levels(b,r){
  if(!matched(b,r))return [];
  return b.levels.filter(q=>q[0]===r.symbol).map(([symbol,strike,amount])=>({
   symbol,strike,amount,distance:pips(symbol,+strike-r.bid),within:Math.abs(+strike-r.bid)<=r.move+1e-12
  })).sort((a,c)=>Math.abs(a.distance)-Math.abs(c.distance));
 }
 function windows(b,rows,symbol='EURUSD'){
  const byStart=new Map(rows.filter(r=>r.symbol===symbol).map(r=>[Date.parse(r.start),r]));
  const t=Date.parse(b.cut);
  return [5,4,3,2,1].map(h=>{
   const start=t-h*3600000,r=byStart.get(start);
   return {start,end:start+21600000,r,eligible:canUse(b,r),high:matched(b,r),matches:levels(b,r)};
  });
 }
 window.FX_BOARD={board,archive,cutoff,valid,canUse,matched,levels,windows,pips};
})();
